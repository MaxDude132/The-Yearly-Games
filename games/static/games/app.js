// Small touches on top of the server-rendered pages: press feedback, scrolling the story,
// the phone story/board switch, the "here" ticks, photo upload and live updates. All game logic is on the server.
let pressing = false;

// Show the press and send the form at once: the pressed look stays until the next page shows.
// One tap only: a second tap while the page loads is ignored.
document.addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled || !button.form || (button.type && button.type !== 'submit')) return;
  event.preventDefault();
  if (pressing) return;
  pressing = true;
  button.classList.add('pressed');
  navigator.vibrate?.(12); // a short buzz on Android; iPhones ignore this
  button.form.requestSubmit(button);
});

// Coming back with the browser's back button restores the page as it was: undo the press.
window.addEventListener('pageshow', () => {
  pressing = false;
  document.querySelectorAll('button.pressed').forEach((button) => button.classList.remove('pressed'));
});

// iPhone Safari only shows the :active press style if the page listens for touches.
document.addEventListener('touchstart', () => {}, { passive: true });

// A chosen photo is sent right away (together with the names typed so far).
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

// Phones show either the story or the tribute board.
document.addEventListener('click', (event) => {
  const toggle = event.target.closest('[data-toggle-board]');
  if (!toggle) return;
  const stage = document.getElementById('stage');
  const showBoard = stage.classList.toggle('show-board');
  toggle.textContent = showBoard ? toggle.dataset.storyLabel : toggle.dataset.boardLabel;
});

// Open the story at the newest round, or at the end if there is nothing new.
const story = document.getElementById('story');
if (story) {
  const firstNew = document.getElementById(`entry-${story.dataset.firstNew}`);
  if (firstNew) firstNew.scrollIntoView({ block: 'start' });
  else story.scrollTop = story.scrollHeight;
}

// Live updates: players answer on their phones, so every page asks the server every few seconds
// whether the game changed, and reloads. If the person is typing or choosing something, a button
// offers the update instead, so nothing they entered is lost.
const liveUrl = document.body.dataset.liveUrl;
if (liveUrl) {
  const CHECK_EVERY = 2000; // milliseconds
  const banner = document.querySelector('[data-live-banner]');
  let edited = false;
  document.addEventListener('input', () => { edited = true; });

  const reload = () => {
    // The host's game page opens at the start of the newest round, as after pressing Continue.
    if (document.getElementById('story')) location.href = `${location.pathname}?new=1`;
    else location.reload();
  };

  const check = async () => {
    if (document.hidden || pressing) return;
    try {
      const response = await fetch(liveUrl, { cache: 'no-store' });
      const { version } = await response.json();
      if (String(version) === document.body.dataset.version) return;
      const busy = edited || document.activeElement?.matches('input, select, textarea')
        || document.querySelector('details[open][data-popover]');
      if (busy) {
        banner.classList.replace('hidden', 'flex');
      } else {
        reload();
      }
    } catch {
      // offline for a moment: try again on the next check
    }
  };

  setInterval(check, CHECK_EVERY);
  document.addEventListener('visibilitychange', check);
  document.addEventListener('click', (event) => {
    if (event.target.closest('[data-live-reload]')) reload();
  });
}

// The cannon: one boom per fallen face in the sky, once per round, if this browser turned the sound on.
// The boom is made by the browser (no sound file): a low thump and a burst of rumble.
const CANNON_STAGGER = 800; // milliseconds between two shots, as FALLEN_STAGGER in views.py
const cannonsOn = () => { try { return localStorage.getItem('cannons') === 'on'; } catch { return false; } };

const boom = (audio, delay) => {
  const start = audio.currentTime + delay / 1000;
  const thump = audio.createOscillator();
  const thumpVolume = audio.createGain();
  thump.frequency.setValueAtTime(90, start);
  thump.frequency.exponentialRampToValueAtTime(30, start + 0.8);
  thumpVolume.gain.setValueAtTime(0.9, start);
  thumpVolume.gain.exponentialRampToValueAtTime(0.001, start + 1.2);
  thump.connect(thumpVolume).connect(audio.destination);
  thump.start(start);
  thump.stop(start + 1.2);

  const noise = audio.createBuffer(1, audio.sampleRate, audio.sampleRate);
  noise.getChannelData(0).forEach((_, i, samples) => { samples[i] = Math.random() * 2 - 1; });
  const rumble = audio.createBufferSource();
  const muffle = audio.createBiquadFilter();
  const rumbleVolume = audio.createGain();
  rumble.buffer = noise;
  muffle.type = 'lowpass';
  muffle.frequency.value = 400;
  rumbleVolume.gain.setValueAtTime(0.6, start);
  rumbleVolume.gain.exponentialRampToValueAtTime(0.001, start + 1);
  rumble.connect(muffle).connect(rumbleVolume).connect(audio.destination);
  rumble.start(start);
};

const cannonToggle = document.querySelector('[data-cannon-toggle]');
if (cannonToggle) {
  cannonToggle.setAttribute('aria-pressed', cannonsOn());
  cannonToggle.addEventListener('click', () => {
    try { localStorage.setItem('cannons', cannonsOn() ? 'off' : 'on'); } catch { return; }
    cannonToggle.setAttribute('aria-pressed', cannonsOn());
    if (cannonsOn()) boom(new AudioContext(), 0); // one test shot
  });
}

const sky = document.querySelector('[data-fallen]');

// On the TV, the screen goes dark and counts down before the faces of the fallen appear,
// once per round. The faces and the shots wait for it (--suspense, suspenseMs).
const SUSPENSE_SECONDS = 3;
const suspenseScreen = document.querySelector('[data-suspense]');
const suspenseKey = sky && `suspense-${sky.dataset.round}`;
let suspenseMs = 0;
if (sky && suspenseScreen && !sessionStorage.getItem(suspenseKey)) {
  sessionStorage.setItem(suspenseKey, 'shown');
  suspenseMs = SUSPENSE_SECONDS * 1000;
  sky.style.setProperty('--suspense', `${SUSPENSE_SECONDS}s`);
  const overlay = document.createElement('div');
  overlay.className = 'fixed inset-0 z-40 flex flex-col items-center justify-center gap-6 bg-ground/95 text-center';
  overlay.innerHTML = '<p class="m-0 font-display text-[clamp(2rem,5vw,4.5rem)] font-black text-moss uppercase"></p>'
    + '<p class="m-0 font-display text-[clamp(5rem,14vw,12rem)] leading-none font-black text-blood tabular-nums"></p>';
  const [label, count] = overlay.children;
  label.textContent = suspenseScreen.dataset.suspense;
  let left = SUSPENSE_SECONDS;
  count.textContent = left;
  document.body.append(overlay);
  const tick = setInterval(() => {
    left -= 1;
    count.textContent = left;
    if (left > 0) return;
    clearInterval(tick);
    overlay.remove();
    sky.scrollIntoView({ block: 'center' });
  }, 1000);
}

const skyKey = sky && `cannons-${sky.dataset.round}`;
if (sky && cannonsOn() && !sessionStorage.getItem(skyKey)) {
  sessionStorage.setItem(skyKey, 'fired'); // the page reloads often: fire once per round
  const audio = new AudioContext();
  const fire = () => sky.querySelectorAll('figure')
    .forEach((_, order) => boom(audio, suspenseMs + order * CANNON_STAGGER));
  if (audio.state === 'running') fire();
  // shortcut: a browser may block sound until the page is touched; then the shots wait for the first tap.
  else document.addEventListener('pointerdown', () => audio.resume().then(fire), { once: true });
}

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

// Emoji reactions, sent from a phone without reloading the page.
const reactionBar = document.querySelector('[data-reactions]');
if (reactionBar) {
  const token = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
  reactionBar.addEventListener('click', (event) => {
    const button = event.target.closest('[data-emoji]');
    if (!button) return;
    const body = new FormData();
    body.append('emoji', button.dataset.emoji);
    fetch(reactionBar.dataset.reactUrl, { method: 'POST', body, headers: { 'X-CSRFToken': token } }).catch(() => {});
    button.animate([{ transform: 'scale(1.5)' }, { transform: 'scale(1)' }], 250);
  });
}

// On the TV, the reactions float up from the bottom of the screen with the sender's name.
const REACTION_POLL = 1500; // milliseconds
const REACTION_SHOWN = 4000; // as long as the float-up animation
const reactionFeed = document.querySelector('[data-reaction-feed]');
if (reactionFeed) {
  let after = Number(reactionFeed.dataset.after);
  const float = ({ id, emoji, name }) => {
    after = Math.max(after, id);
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
    try {
      const response = await fetch(`${reactionFeed.dataset.url}?after=${after}`);
      (await response.json()).reactions.forEach(float);
    } catch { /* offline for a moment: the next poll catches up */ }
  }, REACTION_POLL);
}

// Background music: the menu's during setup, the Games' during the game (data-music on <body>).
// Off until turned on in this browser, so the TV and the host's screen don't both play it.
const musicFile = document.body.dataset.music;
const musicToggle = document.querySelector('[data-music-toggle]');
const musicOn = () => { try { return localStorage.getItem('music') === 'on'; } catch { return false; } };
if (musicFile) {
  const music = new Audio(musicFile);
  music.loop = true;
  music.volume = 0.5;
  // The page reloads often: carry on where the song was.
  // (Phones ignore a position set before the song is loaded, and do not always say goodbye
  // before leaving a page: so set it once loaded, and remember it as it plays.)
  const resumeKey = `music-at-${musicFile}`;
  music.addEventListener('loadedmetadata', () => {
    music.currentTime = Number(sessionStorage.getItem(resumeKey)) || 0;
  }, { once: true });
  music.addEventListener('timeupdate', () => sessionStorage.setItem(resumeKey, music.currentTime));
  // Another app, another tab, the screen turned off: silence until the page is back.
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) music.pause();
    else if (musicOn()) play();
  });
  // shortcut: a browser may block sound until the page is touched; then the music waits for the first tap.
  const play = () => music.play()
    .catch(() => document.addEventListener('pointerdown', () => musicOn() && music.play(), { once: true }));
  if (musicOn()) play();
  if (musicToggle) {
    musicToggle.setAttribute('aria-pressed', musicOn());
    musicToggle.addEventListener('click', () => {
      try { localStorage.setItem('music', musicOn() ? 'off' : 'on'); } catch { return; }
      musicToggle.setAttribute('aria-pressed', musicOn());
      if (musicOn()) play();
      else music.pause();
    });
  }
}

// The recap's replay: a slider through the map after each round, and a Play button.
const REPLAY_STEP = 1200; // milliseconds per round when playing
document.querySelectorAll('[data-replay]').forEach((replay) => {
  const frames = [...replay.querySelectorAll('[data-frame]')];
  const slider = replay.querySelector('input[type=range]');
  const label = replay.querySelector('[data-frame-label]');
  const playButton = replay.querySelector('[data-replay-play]');
  const show = (index) => {
    frames.forEach((frame, number) => { frame.hidden = number !== index; });
    slider.value = index;
    label.textContent = frames[index].dataset.label;
  };
  let playing = null;
  const stop = () => { clearInterval(playing); playing = null; };
  slider.addEventListener('input', () => { stop(); show(Number(slider.value)); });
  playButton.addEventListener('click', () => {
    if (playing) return stop();
    let index = Number(slider.value) >= frames.length - 1 ? 0 : Number(slider.value);
    show(index);
    playing = setInterval(() => {
      index += 1;
      show(index);
      if (index >= frames.length - 1) stop();
    }, REPLAY_STEP);
  });
  show(frames.length - 1);
});
