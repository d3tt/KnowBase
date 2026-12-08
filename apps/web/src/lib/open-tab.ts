/** Buka tab dulu secara sinkron (agar tidak diblokir pop-up blocker), lalu isi alamatnya. */
export function openInNewTab(getUrl: () => Promise<string>) {
  const tab = window.open("about:blank", "_blank");
  if (tab) tab.opener = null;
  getUrl()
    .then((url) => {
      if (tab) tab.location.href = url;
      else window.location.href = url;
    })
    .catch(() => tab?.close());
}
