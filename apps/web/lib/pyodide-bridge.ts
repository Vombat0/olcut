/* eslint-disable @typescript-eslint/no-explicit-any */
/**
 * Ölçüt — Pyodide Transport Köprüsü
 *
 * Tarayıcı içi Pyodide motorunu yükler, engine dosyalarını FS'ye yazar,
 * ve window.__OLCUT_TRANSPORT__'a Promise tabanlı transport kurar.
 * Motor yüklenirken gelen istekler kuyrukta bekler, hazır olunca çalışır.
 */

import { setTransport } from './transport';

// Global engine durum store'u (basit event emitter)
type EnginePhase =
  | 'idle'
  | 'loading_pyodide'
  | 'loading_packages'
  | 'loading_engine'
  | 'ready'
  | 'error';

interface EngineStatus {
  phase: EnginePhase;
  detail: string;
}

type StatusListener = (status: EngineStatus) => void;

const statusListeners = new Set<StatusListener>();
let currentStatus: EngineStatus = { phase: 'idle', detail: '' };

function emitStatus(phase: EnginePhase, detail: string) {
  currentStatus = { phase, detail };
  statusListeners.forEach((l) => l(currentStatus));
}

export function subscribeEngineStatus(listener: StatusListener): () => void {
  statusListeners.add(listener);
  listener(currentStatus);
  return () => statusListeners.delete(listener);
}

export function getEngineStatus(): EngineStatus {
  return currentStatus;
}

// Köprü hazır değilken gelen istek: yüklemeyi başlat, hazır olınca yönlendir.
// transport.ts'nin HF-static varsayılanı bunu çağırır — böylece loader'ın
// mount edilmesiyle ilk istek arasındaki yarışta bile fetch'e düşülmez.
export async function bridgeRequest(
  input: RequestInfo,
  init?: RequestInit
): Promise<Response> {
  void installPyodideTransport().catch(() => {
    /* hata emitStatus/rejectReady üzerinden kuyruğa ulaşır */
  });
  await getReadyPromise();
  if (!routedTransport) throw new Error('Motor hazır ama transport kurulmadı');
  return routedTransport(input, init);
}

// Kuyruk mekanizması: motor hazır olana kadar gelen istekler bekler
let pyodideReady: Promise<void> | null = null;
let pyodideInstance: any = null;
let resolveReady: (() => void) | null = null;
let rejectReady: ((err: Error) => void) | null = null;
let routedTransport: ((input: RequestInfo, init?: RequestInit) => Promise<Response>) | null = null;
let installInFlight = false;

function getReadyPromise(): Promise<void> {
  if (pyodideReady) return pyodideReady;
  pyodideReady = new Promise<void>((resolve, reject) => {
    resolveReady = resolve;
    rejectReady = reject;
  });
  return pyodideReady;
}

// Base64 encoding: Uint8Array -> binary string -> btoa (chunk'lı, stack overflow önler)
function uint8ArrayToBase64(bytes: Uint8Array): string {
  const CHUNK_SIZE = 0x8000; // 32KB chunks
  let binary = '';
  for (let i = 0; i < bytes.length; i += CHUNK_SIZE) {
    const chunk = bytes.subarray(i, i + CHUNK_SIZE);
    binary += String.fromCharCode.apply(null, Array.from(chunk));
  }
  return btoa(binary);
}

// Path parse helper: decodeURIComponent ile güvenli segment alma
function parseRoute(path: string): { command: string; params: Record<string, string> } | null {
  // /api/compute/... prefix'ini at
  const prefix = '/api/compute';
  if (!path.startsWith(prefix)) return null;
  const rest = path.slice(prefix.length);
  if (!rest.startsWith('/')) return null;

  const segments = rest.split('/').filter((s) => s.length > 0);

  // GET /api/compute/analyses/catalog
  if (rest === '/analyses/catalog' || segments.join('/') === 'analyses/catalog') {
    return { command: 'catalog', params: {} };
  }

  // GET /api/compute/health
  if (rest === '/health' || segments[0] === 'health') {
    return { command: 'health', params: {} };
  }

  // POST /api/compute/analyses (run_analysis)
  if (segments[0] === 'analyses' && segments.length === 1) {
    return { command: 'run_analysis', params: {} };
  }

  // GET /api/compute/analyses/:runId
  if (segments[0] === 'analyses' && segments.length === 2) {
    return { command: 'get_run', params: { run_id: decodeURIComponent(segments[1]) } };
  }

  // POST /api/compute/datasets (upload_dataset)
  if (segments[0] === 'datasets' && segments.length === 1) {
    return { command: 'upload_dataset', params: {} };
  }

  // GET /api/compute/datasets/:id
  if (segments[0] === 'datasets' && segments.length === 2 && segments[1] !== '') {
    return { command: 'get_dataset', params: { dataset_id: decodeURIComponent(segments[1]) } };
  }

  // DELETE /api/compute/datasets/:id
  if (segments[0] === 'datasets' && segments.length === 2 && segments[1] !== '') {
    // Method ayrımı transport'ta yapılır; burada sadece route tanıma
    return { command: 'delete_dataset', params: { dataset_id: decodeURIComponent(segments[1]) } };
  }

  return null;
}

// Ana yükleme fonksiyonu
export async function installPyodideTransport(): Promise<void> {
  if (typeof window === 'undefined') return;

  // Zaten yüklüyse tekrar yükleme
  if (routedTransport) return;
  if (installInFlight) {
    await getReadyPromise();
    return;
  }
  installInFlight = true;

  // t=0 kuyruk transport'u: motor indirilirken gelen istekler burada bekler,
  // hazır olunca routedTransport üzerinden yürür (varsayılan fetch'e DÜŞMEZ)
  setTransport(async (input, init) => {
    await getReadyPromise();
    return routedTransport!(input, init);
  });

  // SPACE_PREFIX: /spaces/owner/space-name formatında
  const match = location.pathname.match(/^\/spaces\/[^/]+\/[^/]+/);
  const SPACE_PREFIX = match ? match[0] : '';

  emitStatus('loading_pyodide', 'Pyodide runtime indiriliyor…');

  // 1. Pyodide CDN yükle (v0.28.3 -> fallback v0.27.7)
  const versions = ['v0.28.3', 'v0.27.7'];

  // pyodide.js klasik (UMD) bir script'tir — ESM import() ile olmaz;
  // <script> etiketiyle yükle ve window.loadPyodide global'ini kullan.
  const injectScript = (src: string) =>
    new Promise<void>((resolve, reject) => {
      const tag = document.createElement('script');
      tag.src = src;
      tag.onload = () => resolve();
      tag.onerror = () => reject(new Error('script yüklenemedi: ' + src));
      document.head.appendChild(tag);
    });

  for (const ver of versions) {
    const indexURL = `https://cdn.jsdelivr.net/pyodide/${ver}/full/`;
    try {
      await injectScript(`${indexURL}pyodide.js`);
      const loadPyodide = (window as any).loadPyodide;
      if (typeof loadPyodide !== 'function') {
        throw new Error(`${ver}: window.loadPyodide yok`);
      }
      pyodideInstance = await loadPyodide({ indexURL });
      break;
    } catch (e) {
      console.warn(`Pyodide ${ver} yüklenemedi, sonraki sürüm deneniyor:`, e);
      continue;
    }
  }

  if (!pyodideInstance) {
    const err = new Error('Pyodide runtime yüklenemedi (tüm sürümler denendi).');
    emitStatus('error', err.message);
    rejectReady?.(err);
    throw err;
  }

  emitStatus('loading_packages', 'numpy, pandas, scipy paketleri yükleniyor…');

  // 2. Paketleri yükle (numpy, pandas, scipy - base deposunda)
  try {
    await pyodideInstance.loadPackage(['numpy', 'pandas', 'scipy']);
  } catch (e) {
    const err = new Error(`Paketler yüklenemedi: ${(e as Error).message}`);
    emitStatus('error', err.message);
    rejectReady?.(err);
    throw err;
  }

  emitStatus('loading_engine', 'Engine dosyaları indiriliyor ve FS\'ye yazılıyor…');

  // 3. Engine dosyalarını fetch et ve FS'ye yaz
  try {
    const manifestUrl = `${SPACE_PREFIX}/engine/manifest.json`;
    const manifestRes = await fetch(manifestUrl);
    if (!manifestRes.ok) {
      throw new Error(`manifest.json bulunamadı: ${manifestRes.status}`);
    }
    const manifest = (await manifestRes.json()) as { files: string[] };

    // FS.mkdirTree için Python kodunu çalıştır
    await pyodideInstance.runPythonAsync(`
import os
def mkdir_tree(path):
    os.makedirs(path, exist_ok=True)
mkdir_tree('/engine')
`);

    // Her .py dosyasını indir ve yaz (alt dizinler için mkdirTree zorunlu —
    // Emscripten FS yalnızca parent varsa yazar, yoksa ham ENOENT fırlatır)
    for (const relPath of manifest.files) {
      if (!relPath.endsWith('.py')) continue;
      const fileUrl = `${SPACE_PREFIX}/engine/${relPath}`;
      const fileRes = await fetch(fileUrl);
      if (!fileRes.ok) {
        console.warn(`Engine dosyası indirilemedi: ${fileUrl} (${fileRes.status})`);
        continue;
      }
      const text = await fileRes.text();
      if (relPath.includes('/')) {
        const parent = '/engine/' + relPath.split('/').slice(0, -1).join('/');
        try {
          pyodideInstance.FS.mkdirTree(parent);
        } catch {
          /* zaten var */
        }
      }
      pyodideInstance.FS.writeFile(`/engine/${relPath}`, text);
    }
    console.log(`engine: ${manifest.files.length} dosya FS'ye yazıldı`);
  } catch (e) {
    const detail = e instanceof Error ? e.stack || e.message : String(e);
    const err = new Error(`Engine dosyaları yüklenemedi: ${detail}`);
    emitStatus('error', err.message);
    rejectReady?.(err);
    throw err;
  }

  // 4. browser_api modülünü import et
  try {
    await pyodideInstance.runPythonAsync(`
import sys
sys.path.insert(0, '/engine')
from browser_api import dispatch_json
`);
  } catch (e) {
    const err = new Error(`browser_api import edilemedi: ${(e as Error).message}`);
    emitStatus('error', err.message);
    rejectReady?.(err);
    throw err;
  }

  // Transport fonksiyonu oluştur
  const transport = async (input: RequestInfo, init: RequestInit = {}): Promise<Response> => {
    // Motor hazır olana kadar bekle
    await getReadyPromise();

    const url = typeof input === 'string' ? input : String(input);
    const method = (init.method || 'GET').toUpperCase();

    // Route parse et
    const route = parseRoute(url);
    if (!route) {
      return new Response(
        JSON.stringify({ error: 'Geçersiz rota', code: 'INVALID_ROUTE' }),
        { status: 404, headers: { 'content-type': 'application/json' } }
      );
    }

    let payloadJson = '{}';

    if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
      const body = init.body;
      if (body instanceof FormData) {
        // upload_dataset: FormData -> file arrayBuffer -> base64
        const file = body.get('file');
        if (!(file instanceof File)) {
          return new Response(
            JSON.stringify({ error: 'Dosya alanında File bekleniyor', code: 'INVALID_FILE' }),
            { status: 400, headers: { 'content-type': 'application/json' } }
          );
        }
        const arrayBuffer = await file.arrayBuffer();
        const base64 = uint8ArrayToBase64(new Uint8Array(arrayBuffer));
        const payload = {
          filename: file.name,
          content_base64: base64,
        };
        payloadJson = JSON.stringify(payload);
      } else if (body instanceof URLSearchParams) {
        // application/x-www-form-urlencoded (nadir)
        const obj: Record<string, string> = {};
        body.forEach((v, k) => (obj[k] = v));
        payloadJson = JSON.stringify(obj);
      } else if (body !== null && body !== undefined) {
        // JSON body
        payloadJson = typeof body === 'string' ? body : JSON.stringify(body);
      }
    }

    // GET/DELETE için query string'den parametre çıkar (run_id, dataset_id zaten route params'ta)
    if (method === 'GET' || method === 'DELETE') {
      // route.params zaten parseRoute'dan geliyor
      payloadJson = JSON.stringify(route.params);
    }

    // Pyodide çağrısı: dispatch_json(command, payloadJson)
    let resultJson: string;
    let pyproxy: any = null;
    try {
      const dispatchJson = pyodideInstance.globals.get('dispatch_json');
      pyproxy = dispatchJson(route.command, payloadJson);
      resultJson = pyproxy.toString(); // JsProxy -> string
    } finally {
      if (pyproxy && typeof pyproxy.destroy === 'function') {
        pyproxy.destroy();
      }
    }

    // Yanıtı parse et ve status belirle
    let parsed: any;
    try {
      parsed = JSON.parse(resultJson);
    } catch {
      parsed = { error: 'Geçersiz JSON yanıtı', code: 'INTERNAL_ERROR' };
    }

    let status = 200;
    if (parsed.error) {
      const msg = String(parsed.error).toLowerCase();
      if (msg.includes('not found') || msg.includes('bulunamadı')) {
        status = 404;
      } else {
        status = 400;
      }
    }

    return new Response(resultJson, {
      status,
      headers: { 'content-type': 'application/json' },
    });
  };

  // Transport'ı kur — kuyruk artık bu transport'a yönlenir
  routedTransport = transport;
  setTransport(transport);
  (window as any).__OLCUT_TRANSPORT__ = transport;

  // Hazır işaretle
  emitStatus('ready', 'Analiz motoru hazır.');
  resolveReady?.();
  pyodideReady = Promise.resolve(); // sonraki çağrılar hemen döner
}