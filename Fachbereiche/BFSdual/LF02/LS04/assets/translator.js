(() => {
  'use strict';
  const chat = 'https://app.ais-chat.schule/ua/characters/63c6b41a-afa0-41d4-99d6-10180030cd8b/dialog?inviteCode=A1K14G1Q';
  const icon = new URL('translator-icon.webp', document.currentScript.src);
  const launcher = document.createElement('a');
  launcher.className = 'bfs-translator no-print';
  launcher.href = chat;
  launcher.setAttribute('aria-label', 'Übersetzer öffnen');
  launcher.setAttribute('aria-haspopup', 'dialog');
  launcher.title = 'Übersetzer';
  const image = new Image(36, 36);
  image.src = icon.href;
  image.alt = '';
  launcher.append(image);

  const dialog = document.createElement('dialog');
  dialog.className = 'ais-help-dialog bfs-translator-dialog';
  dialog.setAttribute('aria-labelledby', 'bfs-translator-title');
  const header = document.createElement('header');
  header.className = 'ais-help-heading';
  const title = document.createElement('strong');
  title.id = 'bfs-translator-title';
  title.textContent = 'Übersetzer';
  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = 'Schließen';
  header.append(title, close);
  const frame = document.createElement('iframe');
  frame.className = 'ais-help-frame';
  frame.title = 'AIS.chat – Übersetzer';
  const note = document.createElement('p');
  note.className = 'ais-help-info';
  note.textContent = 'Falls das Fenster leer bleibt oder die Anmeldung nicht klappt, kann die Einbettung in Moodle eingeschränkt sein.';
  dialog.append(header, frame, note);

  document.body.append(launcher, dialog);
  launcher.addEventListener('click', event => {
    event.preventDefault();
    if (dialog.open) return;
    frame.src = chat;
    dialog.showModal();
  });
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    frame.removeAttribute('src');
    launcher.focus({preventScroll:true});
  });
})();
