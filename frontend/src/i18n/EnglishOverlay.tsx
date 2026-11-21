import { useEffect } from 'react';
import { useI18n } from './index';
import { englishText } from './englishDictionary';

const ATTRS = ['placeholder', 'title', 'aria-label', 'alt'];

/**
 * Guarantees that the English domain renders no Persian text, even from
 * legacy components that still hard-code Persian strings. The .ir domain is
 * never modified because the effect only runs when lang === 'en'.
 */
export const EnglishOverlay = () => {
  const { locale } = useI18n();

  useEffect(() => {
    if (locale !== 'en' && document.documentElement.lang !== 'en') return;

    const translateNode = (node: Node) => {
      const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
      let current: Node | null;
      while ((current = walker.nextNode())) {
        const value = current.nodeValue || '';
        if (!/[\u0600-\u06ff]/.test(value)) continue;
        const next = englishText(value);
        if (next !== value) current.nodeValue = next;
      }
    };

    const translateElement = (element: Element) => {
      for (const attr of ATTRS) {
        const value = element.getAttribute(attr);
        if (value && /[\u0600-\u06ff]/.test(value)) {
          const next = englishText(value);
          if (next !== value) {
            element.setAttribute(attr, next);
          }
        }
      }
    };

    const translate = (root: Node) => {
      translateNode(root);
      if (root instanceof Element) {
        translateElement(root);
        root.querySelectorAll('*').forEach(translateElement);
      }
    };

    translate(document.body);

    const observer = new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        if (mutation.type === 'characterData' || mutation.type === 'childList') {
          if (mutation.target.nodeType === Node.TEXT_NODE) {
            const value = mutation.target.nodeValue || '';
            const next = englishText(value);
            if (next !== value) mutation.target.nodeValue = next;
          } else {
            translate(mutation.target);
          }
        } else if (mutation.type === 'attributes' && mutation.target instanceof Element) {
          translateElement(mutation.target);
        }
      }
    });
    observer.observe(document.body, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATTRS,
    });

    return () => observer.disconnect();
  }, [locale]);

  return null;
};
