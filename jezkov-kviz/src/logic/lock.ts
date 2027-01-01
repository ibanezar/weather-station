/** Zaklep aplikacije: družinske fotografije so v `druzina.enc` šifrirane (AES-GCM, ključ iz gesla prek PBKDF2).
 *  Geslo se ne shrani nikamor; po uspešnem vnosu naprava (če tako izbere) hrani samo izpeljan ključ. */
export interface Sealed { iv: string; data: string }
export interface Pack { v: number; iter: number; salt: string; check: Sealed; files: Record<string, Sealed> }

const KEY_STORE = 'jezkov-kviz-kljuc';
const CHECK_TEXT = 'JEZKOV-KVIZ';
export const b64d = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export const b64e = (u: Uint8Array) => btoa(String.fromCharCode(...u));

/** Naloži šifrirane slike. Brez datoteke (razvoj) ni zaklepa. */
export async function loadPack(): Promise<Pack | null> {
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}druzina.enc`, { cache: 'no-store' });
    if (!r.ok) return null;
    const p = (await r.json()) as Pack;
    return p && p.v === 1 && p.files && p.check ? p : null;
  } catch { return null; }
}

const dec = (key: CryptoKey, s: Sealed) => crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(s.iv) }, key, b64d(s.data));

export async function deriveKey(password: string, p: Pack): Promise<CryptoKey> {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', salt: b64d(p.salt), iterations: p.iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
}

/** Pravilno geslo odšifrira kontrolno besedilo; napačno ne more (AES-GCM preveri oznako). */
export async function verifyKey(key: CryptoKey, p: Pack): Promise<boolean> {
  try { return new TextDecoder().decode(await dec(key, p.check)) === CHECK_TEXT; } catch { return false; }
}

export async function decryptPortraits(key: CryptoKey, p: Pack): Promise<Record<string, string>> {
  const out: Record<string, string> = {};
  for (const [who, s] of Object.entries(p.files)) {
    try { out[who] = URL.createObjectURL(new Blob([await dec(key, s)], { type: 'image/webp' })); } catch { /* ena slika manjka */ }
  }
  return out;
}

export async function rememberKey(key: CryptoKey): Promise<void> {
  try { localStorage.setItem(KEY_STORE, b64e(new Uint8Array(await crypto.subtle.exportKey('raw', key)))); } catch { /* ni shrambe */ }
}
export function forgetKey(): void { try { localStorage.removeItem(KEY_STORE); } catch { /* ni shrambe */ } }
export async function restoreKey(p: Pack): Promise<CryptoKey | null> {
  try {
    const raw = localStorage.getItem(KEY_STORE);
    if (!raw) return null;
    const key = await crypto.subtle.importKey('raw', b64d(raw), 'AES-GCM', true, ['encrypt', 'decrypt']);
    return (await verifyKey(key, p)) ? key : null;
  } catch { return null; }
}
