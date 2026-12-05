// After a round, the faces of the fallen (data-fallen): on the TV a countdown first, and a cannon
// shot per face if this browser turned the sound on. Both happen once per round.
const CANNON_STAGGER = 800; // milliseconds between two shots, as FALLEN_STAGGER in views.py
const SUSPENSE_SECONDS = 3;
const cannonsOn = () => { try { return localStorage.getItem('cannons') === 'on'; } catch { return false; } };

// The boom is made by the browser (no sound file): a low thump and a burst of rumble.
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

// The "Cannon sound" switch in the settings.
document.addEventListener('click', (event) => {
  const toggle = event.target.closest('[data-cannon-toggle]');
  if (!toggle) return;
  try { localStorage.setItem('cannons', cannonsOn() ? 'off' : 'on'); } catch { return; }
  toggle.setAttribute('aria-pressed', cannonsOn());
  if (cannonsOn()) boom(new AudioContext(), 0); // one test shot
});

// The TV goes dark and counts down; returns how long the faces and the shots must wait.
const countdown = (sky, label) => {
  sky.style.setProperty('--suspense', `${SUSPENSE_SECONDS}s`);
  const overlay = document.createElement('div');
  overlay.className = 'fixed inset-0 z-40 flex flex-col items-center justify-center gap-6 bg-ground/95 text-center';
  overlay.innerHTML = '<p class="m-0 font-display text-[clamp(2rem,5vw,4.5rem)] font-black text-moss uppercase"></p>'
    + '<p class="m-0 font-display text-[clamp(5rem,14vw,12rem)] leading-none font-black text-blood tabular-nums"></p>';
  const [title, count] = overlay.children;
  title.textContent = label;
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
  return SUSPENSE_SECONDS * 1000;
};

const fireCannons = (sky, wait) => {
  const audio = new AudioContext();
  const fire = () => sky.querySelectorAll('figure').forEach((_, order) => boom(audio, wait + order * CANNON_STAGGER));
  if (audio.state === 'running') fire();
  // shortcut: a browser may block sound until the page is touched; then the shots wait for the first tap.
  else document.addEventListener('pointerdown', () => audio.resume().then(fire), { once: true });
};

Games.onPage(() => {
  document.querySelector('[data-cannon-toggle]')?.setAttribute('aria-pressed', cannonsOn());
  const sky = document.querySelector('[data-fallen]');
  if (!sky) return;
  let wait = 0;
  const suspense = document.querySelector('[data-suspense]');
  const suspenseKey = `suspense-${sky.dataset.round}`;
  if (suspense && !sessionStorage.getItem(suspenseKey)) {
    sessionStorage.setItem(suspenseKey, 'shown');
    wait = countdown(sky, suspense.dataset.suspense);
  }
  const cannonKey = `cannons-${sky.dataset.round}`;
  if (cannonsOn() && !sessionStorage.getItem(cannonKey)) {
    sessionStorage.setItem(cannonKey, 'fired'); // the page changes often: fire once per round
    fireCannons(sky, wait);
  }
});
