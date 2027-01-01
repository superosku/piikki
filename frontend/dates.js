// The API's times have no time zone ("2027-01-31T18:05:00.123456") and are
// shown as they are

function formatDate(isoString) {
  const [year, month, day] = isoString.split('T')[0].split('-');
  return `${day}.${month}.${year.slice(-2)}`;
}

function formatTime(isoString) {
  return isoString.split('T')[1].slice(0, 5);
}

export { formatDate, formatTime };
