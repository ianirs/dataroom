// Lulubit Data Room — visitor log
// 1) Open the Google Sheet where you want the emails, go to Extensions → Apps Script, paste this file, save.
// 2) Deploy → New deployment → type "Web app" → Execute as: Me → Who has access: Anyone → Deploy.
// 3) Copy the Web app URL into config.js (sheetEndpoint) in the dataroom repo.
// Each visit appends a row to the sheet named below (created if missing; headers added if empty).

var SHEET_NAME = 'EMAILS DATAROOM';

function doPost(e) {
  try {
    var d = JSON.parse(e.postData.contents || '{}');
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sh = ss.getSheetByName(SHEET_NAME);
    if (!sh) sh = ss.insertSheet(SHEET_NAME);
    if (sh.getLastRow() === 0) {
      sh.appendRow(['Date', 'Email', 'Returning', 'Timezone', 'Language', 'Referrer', 'Page', 'User agent']);
      sh.setFrozenRows(1);
    }
    sh.appendRow([new Date(), String(d.email || ''), d.returning ? 'yes' : 'no', String(d.tz || ''), String(d.lang || ''), String(d.ref || ''), String(d.page || ''), String(d.ua || '')]);
    // Optional: email alert on each new (non-returning) visitor. Uncomment and set your address.
    // if (!d.returning) MailApp.sendEmail('ianir@lulubit.app', 'Data room: new visitor ' + d.email, d.email + ' opened the data room (' + (d.tz || '') + ').');
    return ContentService.createTextOutput('ok');
  } catch (err) {
    return ContentService.createTextOutput('error: ' + err);
  }
}

function doGet() { return ContentService.createTextOutput('Lulubit data room logger is running.'); }
