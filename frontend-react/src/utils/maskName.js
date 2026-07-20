// Masks a display name/email, keeping the first 2 and last 2 characters visible
// and replacing everything in between with asterisks, e.g. "John Doe" -> "Jo****oe".
export function maskName(value) {
  if (!value) return value;
  const str = String(value);
  if (str.length <= 4) {
    return str[0] + '*'.repeat(Math.max(str.length - 1, 0));
  }
  const start = str.slice(0, 2);
  const end = str.slice(-2);
  const middle = '*'.repeat(str.length - 4);
  return `${start}${middle}${end}`;
}
