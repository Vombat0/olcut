# Kalite Kısıtları (Constraints)

Son gözden geçirme: 2026-11-28

## Taban (her zaman zorunlu)

- Test zayıflatma yasak: `@pytest.mark.skip`, `xfail`, assertion silme, test dosyası silme
  (gerekçesi commit mesajında yazılmadıkça)
- Yeni bastırma yorumu yasak: `# type: ignore`, `# noqa`, `# pragma: no cover`
  (gerekçesiz)
- Uygulanmamış iskelet yasak: `raise NotImplementedError`, boş `except: pass`, `TODO` bırakılmış fonksiyon
- Kaynak kodda sır/anahtar yasak
- Bu dosya, bir değişikliği geçirmek için ZAYIFLATILAMAZ

## Sayısal kısıtlar

| Boyut | Kural | Kontrol | Nerede koşar |
|---|---|---|---|
| Python sözdizimi | AST parse hatasız | `python3 -m ast` / `ast.parse` | her düzenleme |
| Testler | Tümü geçer, 0 failed | `pytest` | görev sonu, CI |
| Test sayısı | Düşemez | `grep -c "^def test_"` | her commit |
| SPC sayısal eşliği | Referansla relatıf sapma < 1e-6 | `tools/verify` | CI |
| SPC limitleri | 4 ondalık birebir | `tools/verify/spc` | CI |
| Sözleşme uyumu | JSON Schema doğrular | `node packages/contracts/validate.js` | her düzenleme |
| Bağımlılık güvenliği | Yüksek/kritik açık yok | `pip-audit` / `npm audit` | CI |

## Ölçülen, henüz zorunlu olmayan

| Metrik | Bugün | Yön |
|---|---|---|
| Test sayısı (compute) | ~101 | düşemez |
| Kapsam | ölçülmedi | ilk ölçümden sonra sabitlenir |

## İstisnalar

| ID | Kural | Yol | Gerekçe | Sahip | Bitiş |
|---|---|---|---|---|---|
| — | — | — | — | — | — |