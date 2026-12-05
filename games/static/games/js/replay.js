// The recap's replay: a slider through the map after each round, and a Play button.
const REPLAY_STEP = 1200; // milliseconds per round when playing

Games.onPage(() => {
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
});
