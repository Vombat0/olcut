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
 * Kullanım: node scripts/build-hf.mjs
 * Çıktı:    apps/web/.hf-out/  (HF Space köküne gönderilecek statik site)
 */
import { rename, rm, mkdir, cp, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const APPS_WEB = resolve(REPO_ROOT, 'apps', 'web');
const API_DIR = resolve(APPS_WEB, 'app', 'api');
const API_BAK = resolve(APPS_WEB, '.api-ssr-only.bak'); // app/ DIŞINDA olmalı: app/ altındaki her dizin route sayılır
const OUT_DIR = resolve(APPS_WEB, 'out');
const HF_OUT = resolve(APPS_WEB, '.hf-out');

async function main() {
  // 1. route handler'ı geçici olarak kaldır (export modda derlenemez)
  const moved = existsSync(API_DIR);
  if (moved) {
    await rm(API_BAK, { recursive: true, force: true });
    await rename(API_DIR, API_BAK);
    console.log('• app/api geçici olarak kenara alındı');
  }

  try {
    // 2. static export build
    console.log('• next build (BUILD_TARGET=hf) başlıyor...');
    execFileSync(
      resolve(REPO_ROOT, 'node_modules', '.bin', 'next'),
      ['build'],
      {
        cwd: APPS_WEB,
        stdio: 'inherit',
        env: { ...process.env, BUILD_TARGET: 'hf', NEXT_TELEMETRY_DISABLED: '1' },
      }
    );

    if (!existsSync(resolve(OUT_DIR, 'index.html'))) {
      throw new Error(`export çıktısı yok: ${OUT_DIR}/index.html bulunamadı`);
    }

    // 3. out/ → .hf-out/
    await rm(HF_OUT, { recursive: true, force: true });
    await cp(OUT_DIR, HF_OUT, { recursive: true });
    const n = (await readdirCount(HF_OUT));
    console.log(`✓ Paket hazır: apps/web/.hf-out/ (${n} entry)`);
  } finally {
    // 4. app/api'yi geri koy (HER KOŞULDA)
    if (moved) {
      await rm(API_DIR, { recursive: true, force: true });
      await rename(API_BAK, API_DIR);
      console.log('• app/api geri konuldu');
    }
  }
}

async function readdirCount(dir) {
  const { readdir } = await import('node:fs/promises');
  return (await readdir(dir, { recursive: true })).length;
}

main().catch((err) => {
  console.error('✗ build-hf başarısız:', err.message);
  process.exit(1);
});
