#!/usr/bin/env node
/**
 * build-hf.mjs — Hugging Face Static Space paketi üretir.
 *
 * next.config.js BUILD_TARGET=hf iken output:'export' + assetPrefix kullanır.
 * Tek sorun: app/api/compute route handler'ı export modda derlenemez.
 * Çözüm (stage kopyası yerine): build süresince app/api'yi kenara al,
 * apps/web içinde doğrudan build et (node_modules çözümlemesi sorunsuz),
 * out/ → apps/web/.hf-out/, sonra app/api'yi geri koy.
 *
 * Engine paketleme: services/compute'dan gerekli .py dosyalarını .hf-out/engine/ altına kopyalar
 * ve manifest.json üretir.
 *
 * Kullanım: node scripts/build-hf.mjs
 * Çıktı:    apps/web/.hf-out/  (HF Space köküne gönderilecek statik site)
 */
import { rename, rm, mkdir, cp, stat, writeFile, readdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { resolve, dirname, extname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const APPS_WEB = resolve(REPO_ROOT, 'apps', 'web');
const API_DIR = resolve(APPS_WEB, 'app', 'api');
const API_BAK = resolve(APPS_WEB, '.api-ssr-only.bak'); // app/ DIŞINDA olmalı: app/ altındaki her dizin route sayılır
const OUT_DIR = resolve(APPS_WEB, 'out');
const HF_OUT = resolve(APPS_WEB, '.hf-out');
const COMPUTE_SRC = resolve(REPO_ROOT, 'services', 'compute');
const ENGINE_OUT = resolve(HF_OUT, 'engine');

async function main() {
  // 1. route handler'ı geçici olarak kaldır (export modda derlenemez)
  const moved = existsSync(API_DIR);
  if (moved) {
    await rm(API_BAK, { recursive: true, force: true });
    await rename(API_DIR, API_BAK);
    console.log('• app/api geçici olarak kenara alındı');
  }

  try {
    // 2. static export build (NEXT_PUBLIC_HF_STATIC=1 ekle)
    console.log('• next build (BUILD_TARGET=hf, NEXT_PUBLIC_HF_STATIC=1) başlıyor...');
    execFileSync(
      resolve(REPO_ROOT, 'node_modules', '.bin', 'next'),
      ['build'],
      {
        cwd: APPS_WEB,
        stdio: 'inherit',
        env: { ...process.env, BUILD_TARGET: 'hf', NEXT_PUBLIC_HF_STATIC: '1', NEXT_TELEMETRY_DISABLED: '1' },
      }
    );

    if (!existsSync(resolve(OUT_DIR, 'index.html'))) {
      throw new Error(`export çıktısı yok: ${OUT_DIR}/index.html bulunamadı`);
    }

    // 3. out/ → .hf-out/
    await rm(HF_OUT, { recursive: true, force: true });
    await cp(OUT_DIR, HF_OUT, { recursive: true });

    // 4. Engine paketlemesi: services/compute -> .hf-out/engine/
    console.log('• Engine dosyaları paketleniyor...');
    await packageEngine();

    const n = (await readdirCount(HF_OUT));
    console.log(`✓ Paket hazır: apps/web/.hf-out/ (${n} entry)`);
  } finally {
    // 5. app/api'yi geri koy (HER KOŞULDA)
    if (moved) {
      await rm(API_DIR, { recursive: true, force: true });
      await rename(API_BAK, API_DIR);
      console.log('• app/api geri konuldu');
    }
  }
}

async function packageEngine() {
  // Hedef dizini oluştur
  await rm(ENGINE_OUT, { recursive: true, force: true });
  await mkdir(ENGINE_OUT, { recursive: true });

  // Kopyalanacak dosya listesi (göreli yollar manifest için)
  const filesToCopy = [];

  // Ana browser_api.py
  addFile(filesToCopy, resolve(COMPUTE_SRC, 'browser_api.py'), 'browser_api.py');

  // api/ altındaki core.py ve __init__.py
  addFile(filesToCopy, resolve(COMPUTE_SRC, 'api', 'core.py'), 'api/core.py');
  addFile(filesToCopy, resolve(COMPUTE_SRC, 'api', '__init__.py'), 'api/__init__.py');

  // analyses/ altındaki tüm .py (test_* hariç)
  await addDir(filesToCopy, COMPUTE_SRC, 'analyses', resolve(COMPUTE_SRC, 'analyses'));

  // rules/ altındaki tüm .py (test_* hariç)
  await addDir(filesToCopy, COMPUTE_SRC, 'rules', resolve(COMPUTE_SRC, 'rules'));

  // data/ altındaki tüm .py (test_* hariç)
  await addDir(filesToCopy, COMPUTE_SRC, 'data', resolve(COMPUTE_SRC, 'data'));

  // Dosyaları kopyala
  for (const { src, dest } of filesToCopy) {
    await mkdir(dirname(dest), { recursive: true });
    await cp(src, dest);
  }

  // manifest.json oluştur
  const manifest = {
    files: filesToCopy.map((f) => f.rel).sort(),
  };
  await writeFile(resolve(ENGINE_OUT, 'manifest.json'), JSON.stringify(manifest, null, 2), 'utf8');

  console.log(`  → ${filesToCopy.length} engine dosyası kopyalandı`);
  console.log(`  → manifest.json yazıldı (${manifest.files.length} giriş)`);
}

function addFile(list, src, rel) {
  if (!existsSync(src)) {
    console.warn(`  ⚠ Dosya yok, atlanıyor: ${src}`);
    return;
  }
  const dest = resolve(ENGINE_OUT, rel);
  list.push({ src, dest, rel });
}

async function addDir(list, computeRoot, subdir, srcDir) {
  if (!existsSync(srcDir)) return;

  const entries = await readdir(srcDir, { recursive: true, withFileTypes: true });
  for (const entry of entries) {
    if (!entry.isFile()) continue;
    const ext = extname(entry.name);
    if (ext !== '.py') continue;

    // test_*.py ve conftest.py hariç
    const name = entry.name;
    if (name.startsWith('test_') || name === 'conftest.py') continue;

    const fullSrc = resolve(entry.parentPath, entry.name);
    const relPath = relative(computeRoot, fullSrc);
    addFile(list, fullSrc, relPath);
  }
}

async function readdirCount(dir) {
  const entries = await readdir(dir, { recursive: true });
  return entries.length;
}

main().catch((err) => {
  console.error('✗ build-hf başarısız:', err.message);
  process.exit(1);
});