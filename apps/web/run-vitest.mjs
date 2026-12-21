// Starts vitest through a path whose Windows drive letter is upper case, as Node resolves packages (21/12/2026). From a shell opened at
// "d:\…" (VS Code's lower-case drive) the vitest command loaded vitest from "d:" while the tests imported it from "D:", so two copies
// ran and every suite failed with "Cannot read properties of undefined (reading 'config')".
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const here = process.cwd().replace(/^[a-z]:/, (drive) => drive.toUpperCase());
const run = spawnSync(process.execPath, [join(here, "node_modules", "vitest", "vitest.mjs"), ...process.argv.slice(2)], { cwd: here, stdio: "inherit" });
process.exit(run.status ?? 1);
