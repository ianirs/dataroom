// Lulubit Data Room — visitor log
// 1) Open the Google Sheet where you want the emails, go to Extensions → Apps Script, paste this file, save.
// 2) Deploy → New deployment → type "Web app" → Execute as: Me → Who has access: Anyone → Deploy.
//    After any code change: Deploy → Manage deployments → edit → Version: New version → Deploy (URL stays the same).
// 3) Copy the Web app URL into config.js (sheetEndpoint) in the dataroom repo.
// Writes two tabs: EMAILS_TAB (one row per entry through the email gate) and VISITS_TAB (one row per visit,
// updated while the visit lasts: active seconds, scroll depth, sections seen, interactions).

var EMAILS_TAB = 'EMAILS DATAROOM';
var VISITS_TAB = 'VISITAS DATAROOM';
var ALERT_TO = '';   // put an address here to get an alert for each NEW visitor; '' = off
var CLARITY_PROJECT = 'zursmyalro';   // Microsoft Clarity project id, for the recordings link in VISITS_TAB

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);
    var d = JSON.parse(e.postData.contents || '{}');
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    if (d.type === 'session') return logVisit(ss, d);
    var sh = getTab(ss, EMAILS_TAB, ['Fecha y hora', 'Email', 'Visita recurrente', 'Zona horaria', 'Idioma', 'Llegó desde', 'Página', 'Navegador']);
    sh.appendRow([new Date(), String(d.email || ''), d.returning ? 'yes' : 'no', String(d.tz || ''), String(d.lang || ''), String(d.ref || ''), String(d.page || ''), String(d.ua || '')]);
    if (ALERT_TO && !d.returning) MailApp.sendEmail(ALERT_TO, 'Data room: nuevo visitante ' + d.email, d.email + ' abrió el data room (' + (d.tz || '') + ').');
    return ContentService.createTextOutput('ok');
  } catch (err) {
    return ContentService.createTextOutput('error: ' + err);
  } finally {
    try { lock.releaseLock(); } catch (e2) {}
  }
}

function logVisit(ss, d) {
  var sh = getTab(ss, VISITS_TAB, ['Inicio', 'Email', 'Minutos activos', 'Segundos activos', 'Scroll máx %', 'Secciones vistas', 'Interacciones', 'Zona horaria', 'Dispositivo', 'Última actualización', 'ID visita', 'Clarity']);
  var row = [new Date(d.started || Date.now()), String(d.email || ''), Math.round((d.seconds || 0) / 6) / 10, d.seconds || 0, d.scroll || 0, String(d.sections || ''), String(d.actions || ''), String(d.tz || ''), String(d.device || ''), new Date(), String(d.sid || ''), '=HYPERLINK("https://clarity.microsoft.com/projects/view/' + CLARITY_PROJECT + '/impressions";"Ver grabación (filtrar Custom session ID = ' + String(d.sid || '') + ')")'];
  var n = sh.getLastRow();
  if (n > 1) {
    var ids = sh.getRange(2, 11, n - 1, 1).getValues();
    for (var i = ids.length - 1; i >= 0; i--) {
      if (String(ids[i][0]) === String(d.sid)) { sh.getRange(i + 2, 1, 1, row.length).setValues([row]); return ContentService.createTextOutput('ok'); }
    }
  }
  sh.appendRow(row);
  return ContentService.createTextOutput('ok');
}

function getTab(ss, name, headers) {
  var sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
  if (sh.getLastRow() === 0) { sh.appendRow(headers); sh.setFrozenRows(1); sh.getRange(1, 1, 1, headers.length).setFontWeight('bold'); }
  return sh;
}

function doGet() { return ContentService.createTextOutput('Lulubit data room logger is running.'); }
