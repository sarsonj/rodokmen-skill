// `npm run nasadit-ftp`: po exporte a builde spustí ../tools/nasadit_ftp.py (nahratie webu cez SFTP/FTPS/FTP)
// prvým funkčným Pythonom 3 – rovnako ako scripts/data.mjs (Windows: python alebo py -3, inde python3).
// Argumenty za `--` idú nástroju, napr. `npm run nasadit-ftp -- --prijmi-kluc SHA256:…`. Postup: reference/web.md.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("../../tools/nasadit_ftp.py", import.meta.url));
const candidates = process.platform === "win32"
  ? [["python"], ["py", "-3"], ["python3"]]
  : [["python3"], ["python"]];

for (const [cmd, ...pre] of candidates) {
  const probe = spawnSync(cmd, [...pre, "-c", "import sys; sys.exit(sys.version_info < (3, 9))"], { stdio: "ignore" });
  if (probe.status !== 0) continue;
  const run = spawnSync(cmd, [...pre, "-I", "-X", "utf8", script, ...process.argv.slice(2)], { stdio: "inherit" });
  process.exit(run.status ?? 1);
}
console.error("Nenašiel som Python 3.9+ (python3, python ani py -3). Nainštalujte ho (python.org) a skúste to znova.");
process.exit(1);
