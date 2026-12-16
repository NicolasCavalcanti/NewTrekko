/**
 * Registro de supressão LGPD: consulta obrigatória antes de importar guias.
 *
 * Quem pediu exclusão não pode voltar por uma planilha nova. O registro guarda só códigos HMAC-SHA256 do número do
 * CADASTUR e do e-mail. Registro e chave vêm da Central LGPD (privada) e nunca entram neste repositório, que é público:
 *   LGPD_REGISTRO=/caminho/supressao.jsonl LGPD_CHAVE=/caminho/chave.jsonl node scripts/<importador>
 * Sem os dois, ou com a chave errada, o importador para antes de mexer em qualquer dado.
 * Mesma regra de tools/lgpd.py na branch claude/gerador-site.
 */
const fs = require('fs');
const crypto = require('crypto');

function parar(texto) {
  console.error('LGPD: ' + texto);
  process.exit(1);
}

function lerDocs(caminho) {
  if (!caminho) parar('falta o registro de supressão ou a chave (LGPD_REGISTRO e LGPD_CHAVE). A importação não roda sem essa consulta.');
  try {
    return fs.readFileSync(caminho, 'utf8').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l)).filter((d) => d && d.data);
  } catch (e) {
    return parar('não consegui ler o registro ou a chave: ' + e.message);
  }
}

function exigir() {
  const doc = lerDocs(process.env.LGPD_CHAVE)[0];
  const chave = Buffer.from((doc && doc.data.k) || '', 'base64');
  if (chave.length !== 32) parar('arquivo de chave inválido.');
  const docs = lerDocs(process.env.LGPD_REGISTRO);
  if (docs.length === 100 || docs.length === 1000) parar('a exportação do registro pode estar cortada. Exporte com limit=1000 e siga o nextCursor.');
  const registro = new Map(docs.map((d) => [d.id, d.data]));
  const codigo = (tipo, valor) => crypto.createHmac('sha256', chave).update(`${tipo}:${valor}`).digest('hex').slice(0, 32);
  if (!registro.has(codigo('conferencia', 'trekko'))) parar('esta chave não corresponde a este registro.');
  const total = (c) => (registro.get(c) || {}).esc === 'total';
  return {
    /** true quando a pessoa pediu exclusão total, pelo número do CADASTUR ou pelo e-mail. */
    excluido(cert, email) {
      const n = String(cert || '').replace(/\D/g, '').replace(/^0+/, '');
      const e = String(email || '').trim().toLowerCase();
      return (!!n && total(codigo('cert', n))) || (!!e && total(codigo('email', e)));
    },
  };
}

module.exports = { exigir };
