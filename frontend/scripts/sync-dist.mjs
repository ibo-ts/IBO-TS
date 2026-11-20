import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '../..');

const distIndex = path.join(rootDir, 'backend', 'static', 'dist', 'index.html');
const staticIndex = path.join(rootDir, 'backend', 'static', 'index.html');
const pagesIndex = path.join(rootDir, 'pages', 'index.html');
const distDir = path.join(rootDir, 'backend', 'static', 'dist');
const pagesDistDir = path.join(rootDir, 'pages', 'dist');
const manifestPath = path.join(distDir, '.vite', 'manifest.json');

console.log('[sync-dist] Syncing built distribution assets...');

if (!fs.existsSync(distIndex)) {
  console.error('[sync-dist] Error: dist/index.html not found at', distIndex);
  process.exit(1);
}

const htmlContent = fs.readFileSync(distIndex, 'utf-8');

// 1. Sync index.html to backend/static and pages
fs.writeFileSync(staticIndex, htmlContent, 'utf-8');
console.log('[sync-dist] Synced -> backend/static/index.html');

fs.writeFileSync(pagesIndex, htmlContent, 'utf-8');
console.log('[sync-dist] Synced -> pages/index.html');

// 2. Sync full dist folder to pages/dist
fs.cpSync(distDir, pagesDistDir, { recursive: true, force: true });
console.log('[sync-dist] Synced -> pages/dist/');

// 3. Clean up orphaned bundles not in manifest.json
if (fs.existsSync(manifestPath)) {
  try {
    const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
    const entry = manifest['index.html'];
    if (entry) {
      const activeFiles = new Set([
        path.basename(entry.file),
        ...(entry.css || []).map(c => path.basename(c)),
      ]);

      const cleanOrphans = (assetDir) => {
        if (!fs.existsSync(assetDir)) return;
        const files = fs.readdirSync(assetDir);
        for (const file of files) {
          if ((file.endsWith('.js') || file.endsWith('.css')) && file.startsWith('main-') && !activeFiles.has(file)) {
            const filePath = path.join(assetDir, file);
            fs.unlinkSync(filePath);
            console.log(`[sync-dist] Removed orphan bundle: ${file}`);
          }
        }
      };

      cleanOrphans(path.join(distDir, 'assets'));
      cleanOrphans(path.join(pagesDistDir, 'assets'));
    }
  } catch (err) {
    console.warn('[sync-dist] Manifest orphan cleanup warning:', err.message);
  }
}

console.log('[sync-dist] Complete: All landing & distribution files 100% in sync.');

