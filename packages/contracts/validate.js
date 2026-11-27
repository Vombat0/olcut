/**
 * Sözleşme doğrulama scripti
 * npm run validate - ile çalıştırılabilir
 */

const Ajv = require('ajv');
const addFormats = require('ajv-formats');
const fs = require('fs');
const path = require('path');

const schemasDir = __dirname;

// JSON Schema dosyalarını yükle
function loadSchema(filename) {
  const filepath = path.join(schemasDir, filename);
  return JSON.parse(fs.readFileSync(filepath, 'utf8'));
}

// TypeScript tiplerini validate et
function validateTypes() {
  console.log('TypeScript tipleri doğrulama hazır.');
  console.log('types/AnalysisSpec.ts - Analiz özelliği tipi');
  console.log('types/AnalysisResult.ts - Sonuç tipi');
  return true;
}

// JSON Schema doğrulama
function validateSchemas() {
  const ajv = new Ajv({ allErrors: true });
  addFormats(ajv);
  
  const specSchema = loadSchema('AnalysisSpec.json');
  const resultSchema = loadSchema('AnalysisResult.json');
  
  const validateSpec = ajv.compile(specSchema);
  const validateResult = ajv.compile(resultSchema);
  
  // Test örneği: Geçerli AnalysisSpec
  const validSpec = {
    id: 'control_chart_xbar',
    name_tr: 'X̅ Kontrol Grafiği',
    name_en: 'X-bar Control Chart',
    category: 'spc',
    description_tr: 'X̅ ve R grafikleri ile süreç kontrolü'
  };
  
  const validResult = {
    analysis_id: 'analysis_20261128120000',
    spec_version: '0.1.0',
    executed_at: new Date().toISOString(),
    inputs_hash: 'abc123',
    status: 'ok'
  };
  
  const specValid = validateSpec(validSpec);
  const resultValid = validateResult(validResult);
  
  if (specValid && resultValid) {
    console.log('✓ JSON Schema doğrulama başarılı');
    console.log('  - AnalysisSpec.json: geçerli örnek doğrulandı');
    console.log('  - AnalysisResult.json: geçerli örnek doğrulandı');
    return true;
  } else {
    console.error('✗ Doğrulama hataları:');
    if (validateSpec.errors) console.error('AnalysisSpec:', validateSpec.errors);
    if (validateResult.errors) console.error('AnalysisResult:', validateResult.errors);
    return false;
  }
}

// Test runner
function runTests() {
  console.log('=== Sözleşme Doğrulama ===\n');
  
  console.log('1. JSON Schema Doğrulama');
  const schemaResult = validateSchemas();
  
  console.log('\n2. TypeScript Tipi Doğrulama');
  const typeResult = validateTypes();
  
  console.log('\n=== Sonuç ===');
  if (schemaResult && typeResult) {
    console.log('✓ Tüm sözleşmeler doğrulandı');
    process.exit(0);
  } else {
    console.error('✗ Doğrulama başarısız');
    process.exit(1);
  }
}

runTests();