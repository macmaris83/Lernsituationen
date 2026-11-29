"use strict";
for (const disclosure of document.querySelectorAll("[data-task-video]")) {
  const mount = disclosure.querySelector("[data-task-video-player]");
  const template = disclosure.querySelector("[data-task-video-template]");
  if (!mount || !template) continue;
  const render = () => {
    if (disclosure.open) {
      if (!mount.firstElementChild) mount.append(template.content.cloneNode(true));
    } else {
      mount.replaceChildren();
    }
  };
  disclosure.addEventListener("toggle", render);
  render();
}
