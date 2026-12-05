// The pages are rendered by the server. To feel instant and keep the music playing, a tap or a live
// update does not reload the page: the new page is fetched and swapped in ([data-page] and a few
// <body> attributes). Each part of the interface sets itself up with Games.onPage(setUp), which
// runs now and again after every swap. All game logic stays on the server.
const Games = {
  setups: [],
  pressing: false, // a tapped button is waiting for its page: further taps are ignored

  onPage(setUp) {
    this.setups.push(setUp);
    setUp();
  },

  // Sends a form and shows the page that comes back. If anything goes wrong, the browser
  // sends the form itself, the old-fashioned way.
  async submit(form, submitter) {
    const data = new FormData(form, submitter);
    // Read the attributes: form.action and form.method are hidden by fields named "action" or "method".
    const action = new URL(form.getAttribute('action') || location.href, location.href);
    const get = (form.getAttribute('method') || 'get').toLowerCase() === 'get';
    const url = get ? `${action.origin}${action.pathname}?${new URLSearchParams(data)}` : action.href;
    try {
      const response = await fetch(url, get ? {} : { method: 'POST', body: data });
      if (!response.ok) throw new Error(response.status);
      this.swap(await response.text(), response.url);
    } catch {
      form.dataset.native = 'yes';
      form.requestSubmit(submitter);
    }
  },

  // Shows the page at url (a live update).
  async visit(url) {
    try {
      const response = await fetch(url, { cache: 'no-store' });
      if (!response.ok) throw new Error(response.status);
      this.swap(await response.text(), response.url);
    } catch {
      location.href = url;
    }
  },

  swap(html, url) {
    const next = new DOMParser().parseFromString(html, 'text/html');
    const page = next.querySelector('[data-page]');
    if (!page) {
      location.href = url;
      return;
    }
    document.title = next.title;
    document.documentElement.lang = next.documentElement.lang;
    for (const key of ['liveUrl', 'version', 'music']) {
      if (key in next.body.dataset) document.body.dataset[key] = next.body.dataset[key];
      else delete document.body.dataset[key];
    }
    document.querySelector('[data-page]').replaceWith(page);
    document.querySelector('[data-live-banner]')?.classList.replace('flex', 'hidden');
    if (url !== location.href) history.replaceState(null, '', url);
    this.pressing = false;
    this.setups.forEach((setUp) => setUp());
  },
};
