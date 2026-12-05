import Router from "@koa/router";
import formidable from "formidable";
import fs from "fs-extra";
import path from "path";
import { DAEMON_INDEX_HTML } from "../const/index_html";
import FileWriter from "../entity/file_writer";
import { $t } from "../i18n";
import { missionPassport } from "../service/mission_passport";
import FileManager from "../service/system_file";
import InstanceSubsystem from "../service/system_instance";
import uploadManager from "../service/upload_manager";
import { clearUploadFiles } from "../tools/filepath";
import {
  resolveInstanceFileOwnership,
  syncInstancePathOwnership
} from "../tools/file_ownership";
import { sendFile } from "../utils/speed_limit";

import { chunkOwner, checkMissionOwner, checkWriterOwner, setWriterOwner, serializeChunkInit, validChunkSize, validChunkOffset, chunkProof, ownsWriter, cancelOwner, checkActiveOwner } from "../service/skyski_chunk_guard";

const router = new Router();

// Query params arrive as strings. Only an explicit "true"/"1" (or real boolean
// true) means enabled; "0"/"false"/missing stay disabled. Using Boolean() here
// would wrongly treat the string "0"/"false" as enabled.
function queryBoolean(value: unknown): boolean {
  return value === true || value === "true" || value === "1";
}

// Define the HTTP home page display route
router.all("/", async (ctx) => {
  ctx.body = DAEMON_INDEX_HTML;
  ctx.status = 200;
});

router.get("/_skyski/chunk-probe/:nonce", async (ctx) => {
  try { if(!chunkOwner(ctx))throw new Error("disabled");ctx.body=chunkProof(ctx.params.nonce); }
  catch { ctx.status=403;ctx.body="Managed chunk authorization required"; }
});

// File download route
router.get("/download/:key/:fileName", async (ctx) => {
  const key = ctx.params.key;
  const paramsFileName = ctx.params.fileName;
  try {
    // Get the task from the task center
    const mission = missionPassport.getMission(key, "download");
    if (!mission) throw new Error((ctx.body = "Access denied: No task found"));
    const instance = InstanceSubsystem.getInstance(mission.parameter.instanceUuid);
    if (!instance) throw new Error($t("TXT_CODE_http_router.instanceNotExist"));
    if (!FileManager.checkFileName(paramsFileName))
      throw new Error($t("TXT_CODE_http_router.fileNameNotSpec"));

    const cwd = instance.absoluteCwdPath();
    const fileRelativePath = mission.parameter.fileName;

    // Check for file cross-directory security risks
    const fileManager = new FileManager(cwd);
    if (!fileManager.check(fileRelativePath))
      throw new Error((ctx.body = "Access denied: Invalid destination"));

    const fileAbsPath = fileManager.toAbsolutePath(fileRelativePath);
    await sendFile(ctx, fileAbsPath);
    // Consume the passport only after a SUCCESSFUL send: failed attempts
    // (bad name, missing file, aborted validation) must stay retryable with
    // the same link instead of burning the single-use capability.
    missionPassport.deleteMission(key, "download");
  } catch (error: any) {
    if (!ctx.res.headersSent) {
      ctx.body = $t("TXT_CODE_http_router.downloadErr", { error: error.message });
      ctx.status = 500;
    }
  }
});

// Old version upload route
router.post("/upload/:key", async (ctx) => {
  const key = String(ctx.params.key);
  const unzip = queryBoolean(ctx.query.unzip);
  const zipCode = String(ctx.query.code);
  let tmpFiles: formidable.File | formidable.File[] | undefined;
  try {
    // Capture the formidable temp files FIRST so the cleanup below always
    // sees them - even when the passport/instance checks fail right after.
    tmpFiles = ctx.request.files?.file;
    const mission = missionPassport.getMission(key, "upload");
    if (!mission) throw new Error("Access denied: No task found");
    const instance = InstanceSubsystem.getInstance(mission.parameter.instanceUuid);
    if (!instance) throw new Error("Access denied: No instance found");
    const uploadDir = mission.parameter.uploadDir;
    const cwd = instance.absoluteCwdPath();
    if (tmpFiles) {
      let uploadedFile: formidable.File;
      if (tmpFiles instanceof Array) {
        uploadedFile = tmpFiles[0];
      } else if (tmpFiles) {
        uploadedFile = tmpFiles;
      } else {
        throw new Error("Empty File!");
      }

      const originFileName = uploadedFile.originalFilename || "";
      if (!FileManager.checkFileName(path.basename(originFileName)))
        throw new Error("Access denied: Malformed file name");
      const fileManager = new FileManager(cwd);

      const ext = path.extname(originFileName);
      const basename = path.basename(originFileName, ext);

      let tempFileSaveName = basename + ext;
      let counter = 1;

      while (
        fs.existsSync(
          fileManager.toAbsolutePath(path.normalize(path.join(uploadDir, tempFileSaveName)))
        ) &&
        ctx.query.overwrite === "false"
      ) {
        if (counter == 1) {
          tempFileSaveName = `${basename}-copy${ext}`;
        } else {
          tempFileSaveName = `${basename}-copy-${counter}${ext}`;
        }
        counter++;
      }

      let fileSaveRelativePath = path.normalize(path.join(uploadDir, tempFileSaveName));

      if (!fileManager.checkPath(fileSaveRelativePath))
        throw new Error("Access denied: Invalid destination");

      const fileSaveAbsolutePath = fileManager.toAbsolutePath(fileSaveRelativePath);

      await fs.move(uploadedFile.filepath, fileSaveAbsolutePath, {
        overwrite: true
      });
      const ownership = await resolveInstanceFileOwnership(instance);
      if (ownership) await syncInstancePathOwnership(instance, fileSaveAbsolutePath, ownership);

      if (unzip) {
        const instanceFiles = new FileManager(instance.absoluteCwdPath());
        await instanceFiles.unzip(fileSaveAbsolutePath, ".", zipCode, ownership);
      }
      // Success: retire the passport (its mission type only). Failed attempts
      // keep it so the same link can be retried.
      missionPassport.deleteMission(key, "upload");
      ctx.body = "OK";
      return;
    }
    ctx.body = "Access denied: No file found";
    ctx.status = 500;
  } catch (error: any) {
    ctx.body = error.message;
    ctx.status = 500;
  } finally {
    if (tmpFiles) clearUploadFiles(tmpFiles);
  }
});

router.post("/upload-new/:key", async (ctx) => {
  const key = String(ctx.params.key);
  const unzip = queryBoolean(ctx.query.unzip);
  const zipCode = String(ctx.query.code);
  const filename = String(ctx.query.filename);
  const size = Number(ctx.query.size);
  const deleteAfterUnzip = queryBoolean(ctx.query.deleteAfterUnzip);
  let owner:string|null;
  try { owner=chunkOwner(ctx); } catch { ctx.status=403;ctx.body="Managed chunk authorization required";return; }
  if(owner!==null && ctx.query.cancelOwner==="true") {
    if(key!==owner){ctx.status=403;ctx.body="Managed chunk owner mismatch";return;}
    await serializeChunkInit(async()=>{
      cancelOwner(owner!);
      for(const [id,writer] of uploadManager.getUploads())if(ownsWriter(owner!,writer)){await writer.stop();uploadManager.delete(id);}
    });
    ctx.body="OK";return;
  }
  if(owner!==null && ctx.query.status==="true") {
    await serializeChunkInit(async()=>{
      const writer=uploadManager.get(key);
      if(!writer){ctx.status=404;ctx.body="No task found";return;}
      try{checkWriterOwner(owner,writer);checkActiveOwner(owner);}catch{ctx.status=403;ctx.body="Managed chunk writer owner mismatch";return;}
      ctx.body={data:{id:key,received:writer.received},status:200};
    });return;
  }
  if (ctx.query.stop) {
    const writer = uploadManager.get(key);
    if (writer) { try { checkWriterOwner(owner,writer); } catch { ctx.status=403;ctx.body="Managed chunk writer owner mismatch";return; } }
    if(owner!==null){ctx.status=403;ctx.body="Use managed owner cancellation";return;}
    if (writer) {
      await writer.stop();
      uploadManager.delete(key);
      ctx.body = "OK";
      return;
    } else {
      ctx.body = "Access denied: No task found";
      ctx.status = 500;
      return;
    }
  }
  try {
    await serializeChunkInit(async()=>{
    const mission = missionPassport.getMission(key, "upload");
    if (!mission || (owner!==null && mission.end<=Date.now())) throw new Error("Access denied: No task found");
    checkMissionOwner(owner,mission);checkActiveOwner(owner);
    if(owner!==null && (!validChunkSize(size)||unzip||deleteAfterUnzip||ctx.query.overwrite!=="false")) throw new Error("Invalid managed chunk initialization");
    const instance = InstanceSubsystem.getInstance(mission.parameter.instanceUuid);
    if (!instance) throw new Error("Access denied: No instance found");
    const uploadDir = mission.parameter.uploadDir;
    const cwd = instance.absoluteCwdPath();
    const overwrite = ctx.query.overwrite !== "false";
    const filePath = await FileWriter.getPath(cwd, uploadDir, filename, overwrite);
    let fr = uploadManager.getByPath(filePath);
    if(fr) {
      checkWriterOwner(owner,fr.writer);
      if(owner!==null && size!==fr.writer.size) throw new Error("Managed chunk size mismatch");
    }
    if (fr && size != fr.writer.size) {
      uploadManager.delete(fr.id);
      await fr.writer.stop();
      fr = undefined;
    }
    if (!fr) {
      const fileWriter = new FileWriter(
        instance,
        filename,
        size,
        unzip,
        zipCode,
        filePath,
        deleteAfterUnzip,
        owner!==null
      );
      setWriterOwner(owner,fileWriter);
      await fileWriter.init();
      const id = uploadManager.add(fileWriter);
      fr = { id, writer: fileWriter };
      // Empty files never send upload pieces, so finish and release the lock here.
      await fileWriter.completeIfCovered();
    }

    // Success: retire the passport (its mission type only). Failed inits keep
    // it so the same link can be retried.
    missionPassport.deleteMission(key, "upload");
    ctx.body = {
      data: {
        id: fr.id,
        received: fr.writer.received
      },
      status: 200
    };
    if(owner!==null&&!uploadManager.get(fr.id))ctx.set("X-Skyski-Chunk-Complete","1");
    });
    return;
  } catch (error: any) {
    ctx.body = error.message;
    ctx.status = 500;
  }
});

router.post("/upload-piece/:id", async (ctx) => {
  const id = String(ctx.params.id);
  const offset = Number(ctx.query.offset);
  const tmpFiles = ctx.request.files?.file;

  try {
    if (!tmpFiles) {
      ctx.body = "Access denied: No file found";
      ctx.status = 500;
    }

    let uploadedFile: formidable.File;
    if (tmpFiles instanceof Array) {
      uploadedFile = tmpFiles[0];
    } else if (tmpFiles) {
      uploadedFile = tmpFiles;
    } else {
      throw new Error("Empty File!");
    }
    const writer = uploadManager.get(id);
    if (!writer) throw new Error("Access denied: No task found");
    let owner:string|null;
    try { owner=chunkOwner(ctx);checkWriterOwner(owner,writer); } catch { ctx.status=403;ctx.body="Managed chunk authorization required";return; }
    if(owner!==null&&!validChunkOffset(offset,uploadedFile.size,writer.size)) {ctx.status=400;ctx.body="Invalid chunk range";return;}

    const chunk = await fs.readFile(uploadedFile.filepath);
    if(owner!==null&&!validChunkOffset(offset,chunk.length,writer.size)) {ctx.status=400;ctx.body="Invalid chunk range";return;}
    if(owner!==null){
      await serializeChunkInit(async()=>{
        checkActiveOwner(owner);checkWriterOwner(owner,writer);
        if(uploadManager.get(id)!==writer)throw new Error("Access denied: No task found");
        await writer.write(offset,chunk);
        if(!uploadManager.get(id))ctx.set("X-Skyski-Chunk-Complete","1");
      });
      ctx.body="OK";return;
    }
    await writer.write(offset, chunk);

    ctx.body = "OK";
    return;
  } catch (error: any) {
    ctx.body = error.message;
    ctx.status = 500;
  } finally {
    if (tmpFiles) clearUploadFiles(tmpFiles);
  }
});

export default router;
