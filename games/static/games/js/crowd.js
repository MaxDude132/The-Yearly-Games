// The crowd: emoji reactions sent from phones, floating up on the TV, and sharing the recap.

// A phone's emoji: sent without changing the page.
document.addEventListener('click', (event) => {
  const button = event.target.closest('[data-reactions] [data-emoji]');
  if (!button) return;
  const bar = button.closest('[data-reactions]');
  const body = new FormData();
  body.append('emoji', button.dataset.emoji);
  const token = document.querySelector('meta[name=csrf-token]').content;
  fetch(bar.dataset.reactUrl, { method: 'POST', body, headers: { 'X-CSRFToken': token } }).catch(() => {});
  button.animate([{ transform: 'scale(1.5)' }, { transform: 'scale(1)' }], 250);
});

// On the TV, the reactions float up from the bottom of the screen with the sender's name.
const REACTION_POLL = 1500; // milliseconds
const REACTION_SHOWN = 4000; // as long as the float-up animation
let lastReaction = null; // the newest reaction already shown

const float = ({ id, emoji, name }) => {
  lastReaction = Math.max(lastReaction, id);
  const bubble = document.createElement('div');
  bubble.className = 'pointer-events-none fixed bottom-4 z-30 flex flex-col items-center motion-safe:animate-float-up';
  bubble.style.left = `${5 + Math.random() * 85}%`;
  bubble.innerHTML = '<span class="text-7xl"></span><span class="rounded bg-panel/80 px-2 text-lg text-moss"></span>';
  bubble.children[0].textContent = emoji;
  bubble.children[1].textContent = name;
  document.body.append(bubble);
  setTimeout(() => bubble.remove(), REACTION_SHOWN);
};

setInterval(async () => {
  const feed = document.querySelector('[data-reaction-feed]');
  if (!feed) return;
  lastReaction ??= Number(feed.dataset.after);
  try {
    const response = await fetch(`${feed.dataset.url}?after=${lastReaction}`);
    (await response.json()).reactions.forEach(float);
  } catch { /* offline for a moment: the next poll catches up */ }
}, REACTION_POLL);

// "Share the recap": the phone's share sheet, or else the link is copied.
document.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-share-url]');
  if (!button) return;
  const url = button.dataset.shareUrl;
  if (navigator.share) {
    try { await navigator.share({ url }); } catch { /* the person closed the share sheet */ }
    return;
  }
  try {
    await navigator.clipboard.writeText(url);
    button.textContent = button.dataset.copiedLabel;
  } catch {
    prompt('', url); // no clipboard (plain http): show the link to copy by hand
  }
});
