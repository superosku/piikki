// The API's times are in UTC ("2027-01-31T18:05:00.123456+00:00") and are
// shown in the browser's time zone

function pad(number) {
  return String(number).padStart(2, '0');
}

function formatDate(isoString) {
  const date = new Date(isoString);
  const year = String(date.getFullYear()).slice(-2);
  return `${pad(date.getDate())}.${pad(date.getMonth() + 1)}.${year}`;
}

function formatTime(isoString) {
  const date = new Date(isoString);
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export { formatDate, formatTime };
