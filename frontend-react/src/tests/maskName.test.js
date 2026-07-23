import { maskName } from '../utils/maskName';

describe('maskName', () => {
  test('masks a long name, keeping the first 2 and last 2 characters', () => {
    expect(maskName('John Doe')).toBe('Jo****oe');
  });

  test('masks a 4-character name to a single visible leading character', () => {
    // The <=4 branch keeps only str[0] visible, unlike a naive "keep 2+2" scheme —
    // "John" -> "J***", not "Jo**hn".
    expect(maskName('John')).toBe('J***');
  });

  test('masks a 3-character name to a single visible leading character', () => {
    expect(maskName('Joe')).toBe('J**');
  });

  test('leaves a single-character name unchanged', () => {
    expect(maskName('J')).toBe('J');
  });

  test('returns an empty string unchanged (falsy passthrough)', () => {
    expect(maskName('')).toBe('');
  });

  test('returns null unchanged (falsy passthrough)', () => {
    expect(maskName(null)).toBeNull();
  });
});
