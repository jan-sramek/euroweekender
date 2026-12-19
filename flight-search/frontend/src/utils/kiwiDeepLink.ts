import type { LocaleCode } from '../config/locales';
import type { Flight } from '../types/flight';

/** Kiwi.com `lang` / path locale codes (Tequila API supported markets). */
const KIWI_LANG_BY_LOCALE: Record<LocaleCode, string> = {
  en: 'en',
  de: 'de',
  fr: 'fr',
  es: 'es',
  it: 'it',
  pl: 'pl',
  nl: 'nl',
  ro: 'ro',
  tr: 'tr',
  pt: 'pt',
  cs: 'cz',
  hu: 'hu',
  el: 'el',
  sv: 'sv',
  uk: 'ua',
  ru: 'ru',
  bg: 'bg',
  da: 'da',
  fi: 'fi',
  sk: 'sk',
  no: 'no',
  lt: 'lt',
  lv: 'en',
  et: 'ee',
  is: 'is'
};

/** Affiliate id embedded in Tequila deep_links for this project. */
const DEFAULT_KIWI_AFFIL_ID = 'jansramekwf2';

type BookingFlight = Pick<
  Flight,
  'flyFrom' | 'flyTo' | 'localDeparture' | 'localReturnDeparture' | 'deepLink'
>;

function kiwiLang(locale: LocaleCode): string {
  return KIWI_LANG_BY_LOCALE[locale] ?? 'en';
}

/** Wall-clock calendar date from Kiwi local_* timestamps (ignore any Z suffix). */
export function kiwiLocalDate(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const match = iso.match(/^(\d{4})-(\d{2})-(\d{2})/);
  return match ? `${match[1]}-${match[2]}-${match[3]}` : null;
}

function extractAffilId(deepLink: string | null): string {
  if (!deepLink) return DEFAULT_KIWI_AFFIL_ID;
  try {
    const url = new URL(deepLink);
    return url.searchParams.get('affilid')?.trim() || DEFAULT_KIWI_AFFIL_ID;
  } catch {
    return DEFAULT_KIWI_AFFIL_ID;
  }
}

/** Click-time redirect: API re-searches Kiwi and opens the specific itinerary booking page. */
export function buildKiwiBookingPath(
  flightId: number,
  locale: LocaleCode,
  passengers = 1
): string {
  const params = new URLSearchParams({
    locale,
    passengers: String(Math.max(1, Math.floor(passengers) || 1))
  });
  return `/api/flights/${flightId}/booking?${params.toString()}`;
}

/**
 * Fallback Kiwi /deep search URL from airports + dates.
 * Used only when a live itinerary refresh cannot find the flight.
 */
export function buildKiwiBookingUrl(
  flight: BookingFlight,
  locale: LocaleCode,
  passengers = 1
): string | null {
  const from = flight.flyFrom?.trim().toUpperCase();
  const to = flight.flyTo?.trim().toUpperCase();
  const departure = kiwiLocalDate(flight.localDeparture);
  if (!from || !to || !departure) return null;

  const url = new URL('https://www.kiwi.com/deep');
  url.searchParams.set('from', from);
  url.searchParams.set('to', to);
  url.searchParams.set('departure', departure);

  const returnDate = kiwiLocalDate(flight.localReturnDeparture);
  if (returnDate) {
    url.searchParams.set('return', returnDate);
  }

  url.searchParams.set('affilid', extractAffilId(flight.deepLink));
  url.searchParams.set('lang', kiwiLang(locale));
  url.searchParams.set('currency', 'EUR');
  url.searchParams.set('passengers', String(Math.max(1, Math.floor(passengers) || 1)));

  return url.toString();
}

/** Locale-only tweak for an existing kiwi.com URL (does not strip expired booking_token). */
export function localizeKiwiDeepLink(deepLink: string | null, locale: LocaleCode): string | null {
  if (!deepLink) return null;

  try {
    const url = new URL(deepLink);
    if (!url.hostname.toLowerCase().includes('kiwi.com')) {
      return deepLink;
    }

    const lang = kiwiLang(locale);
    url.searchParams.set('lang', lang);

    const pathLocalePattern =
      /^\/(en|de|fr|es|it|pl|nl|ro|tr|pt|cz|cs|hu|el|sv|ua|uk|ru|bg|da|fi|sk|no|lt|ee|is|gb|us)(\/|$)/i;
    if (pathLocalePattern.test(url.pathname)) {
      url.pathname = url.pathname.replace(pathLocalePattern, `/${lang}$2`);
    }

    return url.toString();
  } catch {
    return deepLink;
  }
}
