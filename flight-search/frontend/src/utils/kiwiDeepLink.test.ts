import { describe, expect, it } from 'vitest';
import {
  buildKiwiBookingPath,
  buildKiwiBookingUrl,
  kiwiLocalDate,
  localizeKiwiDeepLink
} from './kiwiDeepLink';
import type { Flight } from '../types/flight';

function flight(partial: Partial<Flight> = {}): Flight {
  return {
    id: 1,
    countryTo: 'North Macedonia',
    countryFrom: 'Czechia',
    deepLink:
      'https://www.kiwi.com/deep?affilid=jansramekwf2&currency=EUR&from=PRG&lang=en&passengers=1&to=SKP&booking_token=EXPIRED',
    fareAdults: 40,
    nightsInDest: 2,
    price: 40,
    technicalStops: 0,
    technicalStopsReturn: 0,
    durationDeparture: 120,
    durationReturn: 120,
    flyTo: 'SKP',
    flyFrom: 'PRG',
    cityFrom: 'Prague',
    cityTo: 'Skopje',
    cityCodeFrom: 'PRG',
    cityCodeTo: 'SKP',
    localArrival: '2027-03-19T23:55:00Z',
    localDeparture: '2027-03-19T21:20:00Z',
    localReturnDeparture: '2027-03-21T05:45:00Z',
    localReturnArrival: '2027-03-21T08:10:00Z',
    availabilitySeats: 3,
    ...partial
  };
}

describe('kiwiLocalDate', () => {
  it('reads the calendar date and ignores Z', () => {
    expect(kiwiLocalDate('2027-03-19T21:20:00Z')).toBe('2027-03-19');
  });

  it('returns null for missing values', () => {
    expect(kiwiLocalDate(null)).toBeNull();
    expect(kiwiLocalDate(undefined)).toBeNull();
    expect(kiwiLocalDate('')).toBeNull();
  });
});

describe('buildKiwiBookingPath', () => {
  it('points Book at the live booking redirect', () => {
    expect(buildKiwiBookingPath(42, 'cs', 2)).toBe(
      '/api/flights/42/booking?locale=cs&passengers=2'
    );
  });
});

describe('buildKiwiBookingUrl', () => {
  it('builds a durable deep link with dates and no booking_token', () => {
    const url = new URL(buildKiwiBookingUrl(flight(), 'de', 2)!);

    expect(url.origin + url.pathname).toBe('https://www.kiwi.com/deep');
    expect(url.searchParams.get('from')).toBe('PRG');
    expect(url.searchParams.get('to')).toBe('SKP');
    expect(url.searchParams.get('departure')).toBe('2027-03-19');
    expect(url.searchParams.get('return')).toBe('2027-03-21');
    expect(url.searchParams.get('affilid')).toBe('jansramekwf2');
    expect(url.searchParams.get('lang')).toBe('de');
    expect(url.searchParams.get('currency')).toBe('EUR');
    expect(url.searchParams.get('passengers')).toBe('2');
    expect(url.searchParams.get('booking_token')).toBeNull();
    expect(url.searchParams.get('flightsId')).toBeNull();
  });

  it('omits return for one-way flights', () => {
    const url = new URL(
      buildKiwiBookingUrl(flight({ localReturnDeparture: null }), 'en', 1)!
    );
    expect(url.searchParams.get('departure')).toBe('2027-03-19');
    expect(url.searchParams.has('return')).toBe(false);
  });

  it('still builds when stored deepLink is missing', () => {
    const url = buildKiwiBookingUrl(flight({ deepLink: null }), 'cs');
    expect(url).toContain('affilid=jansramekwf2');
    expect(url).toContain('lang=cz');
  });

  it('returns null without airports or departure date', () => {
    expect(buildKiwiBookingUrl(flight({ flyFrom: '' }), 'en')).toBeNull();
    expect(buildKiwiBookingUrl(flight({ localDeparture: 'bad' }), 'en')).toBeNull();
  });
});

describe('localizeKiwiDeepLink', () => {
  it('sets lang on kiwi.com links', () => {
    const url = localizeKiwiDeepLink('https://www.kiwi.com/deep?from=PRG&to=SKP&lang=en', 'fr');
    expect(url).toContain('lang=fr');
  });
});
