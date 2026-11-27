# Ölçüt - Orkestrasyon Takip Rehberi

Bu dizin, AI Orchestra veya OpenCode ortamındaki proje yönetimine aittir.

## Dizin Yapısı

```
.orchestrator/
├── project-management/
│   ├── project-charter.json    # Proje tanımı ve hedefler
│   ├── wbs.json               # Work Breakdown Structure
│   └── task-dependencies.json # Görev bağımlılıkları (DAG)
├── execution/
│   └── agent-assignments.json # Görev atamaları
└── performance/
    └── credits.json           # Kullanım izleme
```

## Dosya Açıklamaları

### project-management/project-charter.json
- Projenin hedefi, kapsamı ve başarı kriterleri
- Hedef kullanıcı: Kalite/üretim mühendisleri
- Kapsam dışı: AI özellikleri, Gage R&R v1.1

### project-management/wbs.json
- 4 ana faz: F0 (Ön hazırlık), F1 (Çekirdek altyapı), F2 (Kural motoru), F3 (İşlem kontrolü), F4 (Kullanıcı deneyimi)
- Her iş paketi için: wbs_id, task_id, objective, deliverable, acceptance_criteria, dependencies

### project-management/task-dependencies.json
- Directed Acyclic Graph (DAG)
- Bağımlılık türleri: finish-to-start, start-to-start
- Parallel çalışma fırsatları

### execution/agent-assignments.json
- Görev atamaları (complete template)
- Primary ve backup modeller

### performance/credits.json
- Token ve kredi takibi template'i

## Kullanım

Bu dosyalar, OpenChamber'a bağlı ajanların proje ilerlemesini takip etmesi için kullanılır. Yeni görevler eklendiğinde bu dosyalara güncelleme yapılmalıdır.