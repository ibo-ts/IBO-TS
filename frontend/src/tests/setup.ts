import { vi } from 'vitest';

const storage: Record<string, string> = {};

const mockStorage: Storage = {
  getItem: (key: string) => (key in storage ? storage[key] : null),
  setItem: (key: string, value: string) => {
    storage[key] = String(value);
  },
  removeItem: (key: string) => {
    delete storage[key];
  },
  clear: () => {
    for (const key of Object.keys(storage)) {
      delete storage[key];
    }
  },
  key: (index: number) => Object.keys(storage)[index] || null,
  get length() {
    return Object.keys(storage).length;
  },
};

Object.defineProperty(globalThis, 'localStorage', {
  value: mockStorage,
  writable: true,
  configurable: true,
});

if (typeof (globalThis as any).window === 'undefined') {
  (globalThis as any).window = globalThis;
}

Object.defineProperty((globalThis as any).window, 'localStorage', {
  value: mockStorage,
  writable: true,
  configurable: true,
});

// Minimal lightweight mock DOM for headless Node test environment
if (typeof (globalThis as any).document === 'undefined') {
  const elements = new Map<string, any>();

  const mockDoc = {
    documentElement: {
      lang: 'fa',
      dir: 'rtl',
    },
    body: {
      appendChild: (child: any) => {
        if (child.id) elements.set(child.id, child);
        return child;
      },
      removeChild: (child: any) => {
        if (child.id) elements.delete(child.id);
        return child;
      },
    },
    getElementById: (id: string) => elements.get(id) || null,
    createElement: (tag: string) => {
      let _text = '';
      const el: any = {
        tagName: tag.toUpperCase(),
        id: '',
        className: '',
        get innerText() { return _text; },
        set innerText(v: string) { _text = v; },
        get textContent() {
          return _text || el.children.map((c: any) => c.textContent).join(' ');
        },
        set textContent(v: string) { _text = v; },
        children: [] as any[],
        classList: {
          add: vi.fn(),
          remove: vi.fn(),
          contains: vi.fn(() => false),
        },
        appendChild: (child: any) => {
          el.children.push(child);
          if (child.id) elements.set(child.id, child);
          return child;
        },
        remove: () => {
          if (el.id) elements.delete(el.id);
        },
      };
      return el;
    },
  };

  (globalThis as any).document = mockDoc;
  (globalThis as any).window.document = mockDoc;
}

if (typeof (globalThis as any).requestAnimationFrame === 'undefined') {
  (globalThis as any).requestAnimationFrame = (cb: () => void) => setTimeout(cb, 0);
  (globalThis as any).window.requestAnimationFrame = (globalThis as any).requestAnimationFrame;
}
