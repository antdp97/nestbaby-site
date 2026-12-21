// Same window as the app: Christmas art from 15 December through 10 January.
const now = new Date(), m = now.getMonth(), d = now.getDate();
if ((m === 11 && d >= 15) || (m === 0 && d <= 10)) {
  for (const img of document.querySelectorAll('img[data-xmas]')) img.src = img.dataset.xmas;
}
