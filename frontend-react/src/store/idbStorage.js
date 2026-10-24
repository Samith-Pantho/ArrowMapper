import { get, set, del, keys, delMany, createStore } from 'idb-keyval';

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
  // Deletes `baseKey` and every `baseKey::…` key under it (one user's base draft plus
  // all of their per-(document, version) drafts), cancelling any debounced write to
  // them first so a pending write can't recreate a key after it has been deleted.
  // Matching on the `::` separator keeps user "u1" from also matching user "u12".
  removeByKeyPrefix: async (baseKey) => {
    const matches = (name) => name === baseKey || String(name).startsWith(`${baseKey}::`);
    for (const name of [...pendingTimers.keys()]) {
      if (matches(name)) {
        clearTimeout(pendingTimers.get(name));
        pendingTimers.delete(name);
      }
    }
    const toDelete = (await keys(store)).filter(matches);
    if (toDelete.length) await delMany(toDelete, store);
  },
};
