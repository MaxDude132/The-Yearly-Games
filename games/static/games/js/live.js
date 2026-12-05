// Live updates: players answer on their phones, so every page asks the server every few seconds
// whether the game changed, and shows the new page. If the person is typing or choosing something,
// a button offers the update instead, so nothing they entered is lost.
const CHECK_EVERY = 2000; // milliseconds
let edited = false;
document.addEventListener('input', () => { edited = true; });
Games.onPage(() => { edited = false; });

const showLatest = () => {
  // The host's game page opens at the start of the newest round, as after pressing Continue.
  Games.visit(document.getElementById('story') ? `${location.pathname}?new=1` : location.href);
};

const checkForChanges = async () => {
  const liveUrl = document.body.dataset.liveUrl;
  if (!liveUrl || document.hidden || Games.pressing) return;
  try {
    const response = await fetch(liveUrl, { cache: 'no-store' });
    const { version } = await response.json();
    if (String(version) === document.body.dataset.version) return;
    const busy = edited || document.activeElement?.matches('input, select, textarea')
      || document.querySelector('details[open][data-popover]');
    if (busy) document.querySelector('[data-live-banner]').classList.replace('hidden', 'flex');
    else showLatest();
  } catch {
    // offline for a moment: try again on the next check
  }
};

setInterval(checkForChanges, CHECK_EVERY);
document.addEventListener('visibilitychange', checkForChanges);
document.addEventListener('click', (event) => {
  if (event.target.closest('[data-live-reload]')) showLatest();
});
