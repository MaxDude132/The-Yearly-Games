// Background music: the menu's during setup, the Games' during the game (data-music on <body>).
// Off until turned on in this browser, so the TV and the host's screen don't both play it.
// Pages are swapped, not reloaded (page.js), so the song plays on; it pauses while the page is hidden.
const music = new Audio();
music.loop = true;
music.volume = 0.5;
const musicOn = () => { try { return localStorage.getItem('music') === 'on'; } catch { return false; } };

// After a real reload (or coming back to the site), the song carries on where it was.
// (Phones ignore a position set before the song is loaded: so set it once loaded.)
const resumeKey = () => `music-at-${music.dataset.file}`;
music.addEventListener('loadedmetadata', () => {
  music.currentTime = Number(sessionStorage.getItem(resumeKey())) || 0;
});
music.addEventListener('timeupdate', () => sessionStorage.setItem(resumeKey(), music.currentTime));

// shortcut: a browser may block sound until the page is touched; then the music waits for the first tap.
const play = () => music.play()
  .catch(() => document.addEventListener('pointerdown', () => musicOn() && music.play(), { once: true }));

const playThisPagesSong = () => {
  const file = document.body.dataset.music;
  if (!file) {
    music.pause();
    return;
  }
  if (music.dataset.file !== file) { // setup → Games: change the song
    music.dataset.file = file;
    music.src = file;
  }
  if (musicOn() && !document.hidden) play();
};

Games.onPage(() => {
  document.querySelector('[data-music-toggle]')?.setAttribute('aria-pressed', musicOn());
  playThisPagesSong();
});

// Another app, another tab, the screen turned off: silence until the page is back.
document.addEventListener('visibilitychange', () => {
  if (document.hidden) music.pause();
  else playThisPagesSong();
});

// The "Music" switch in the settings.
document.addEventListener('click', (event) => {
  const toggle = event.target.closest('[data-music-toggle]');
  if (!toggle) return;
  try { localStorage.setItem('music', musicOn() ? 'off' : 'on'); } catch { return; }
  toggle.setAttribute('aria-pressed', musicOn());
  if (musicOn()) playThisPagesSong();
  else music.pause();
});
