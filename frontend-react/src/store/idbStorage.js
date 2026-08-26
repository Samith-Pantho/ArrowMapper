import { get, set, del, createStore } from 'idb-keyval';

// Dedicated IDB database/store, rather than idb-keyval's default 'keyval-store' —
// keeps our keys out of any shared database another library on the origin might use.
const store = createStore('arrowmapper', 'zustand');

// zustand's persist middleware calls storage.setItem after every single state
// change (e.g. every keystroke). Debounce per key so rapid edits collapse into
// one IndexedDB write instead of hammering it.
const WRITE_DEBOUNCE_MS = 800;
const pendingTimers = new Map();

export const idbStorage = {
  getItem: async (name) => {
    const value = await get(name, store);
    return value ?? null;
  },
  setItem: (name, value) =>
    new Promise((resolve, reject) => {
      clearTimeout(pendingTimers.get(name));
      pendingTimers.set(name, setTimeout(async () => {
        pendingTimers.delete(name);
        try {
          await set(name, value, store);
          resolve();
        } catch (err) {
          reject(err);
        }
      }, WRITE_DEBOUNCE_MS));
    }),
  removeItem: async (name) => {
    clearTimeout(pendingTimers.get(name));
    pendingTimers.delete(name);
    await del(name, store);
  },
};
