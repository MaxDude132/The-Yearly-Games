// The story, the phone's story/tribute switch, the "here" ticks and photo uploads.

// Open the story at the newest round, or at the end if there is nothing new.
Games.onPage(() => {
  const story = document.getElementById('story');
  if (!story) return;
  const firstNew = document.getElementById(`entry-${story.dataset.firstNew}`);
  if (firstNew) firstNew.scrollIntoView({ block: 'start' });
  else story.scrollTop = story.scrollHeight;
});

// Phones show either the story or the tribute board.
document.addEventListener('click', (event) => {
  const toggle = event.target.closest('[data-toggle-board]');
  if (!toggle) return;
  const stage = document.getElementById('stage');
  const showBoard = stage.classList.toggle('show-board');
  toggle.textContent = showBoard ? toggle.dataset.storyLabel : toggle.dataset.boardLabel;
});

// A chosen photo is sent right away (together with the names typed so far); a "here" tick too.
document.addEventListener('change', async (event) => {
  const input = event.target;
  if (input.matches('input[data-photo]') && input.files.length) {
    input.form.requestSubmit(input.form.querySelector('button[value=save]'));
  } else if (input.matches('input[data-present-url]')) {
    const body = new URLSearchParams({ present: input.checked ? '1' : '0' });
    const token = document.querySelector('meta[name=csrf-token]').content;
    const response = await fetch(input.dataset.presentUrl, { method: 'POST', body, headers: { 'X-CSRFToken': token } });
    if (!response.ok) input.checked = !input.checked; // e.g. a question is open: undo the tick
  }
});
