// A tapped button shows its press at once and sends its form; the next page is swapped in
// (page.js). One tap only: a second tap while the page comes is ignored.
document.addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled || !button.form || (button.type && button.type !== 'submit')) return;
  if (button.form.dataset.native) return; // page.js gave up on the swap: let the browser send it
  event.preventDefault();
  if (Games.pressing) return;
  Games.pressing = true;
  button.classList.add('pressed');
  navigator.vibrate?.(12); // a short buzz on Android; iPhones ignore this
  if (button.form.hasAttribute('data-reload')) button.form.requestSubmit(button);
  else Games.submit(button.form, button);
});

// Coming back with the browser's back button restores the page as it was: undo the press.
window.addEventListener('pageshow', () => {
  Games.pressing = false;
  document.querySelectorAll('button.pressed').forEach((button) => button.classList.remove('pressed'));
});

// iPhone Safari only shows the :active press style if the page listens for touches.
document.addEventListener('touchstart', () => {}, { passive: true });
