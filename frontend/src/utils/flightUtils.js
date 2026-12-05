/**
 * Pure telemetry, categorization, dead-reckoning, and WebSocket resolution helpers.
 */

export const METERS_TO_FEET = 3.28084;
export const MPS_TO_KNOTS = 1.94384;
export const METERS_PER_DEG_LAT = 111320;

export const DEMO_FLIGHTS = [
  {
    icao: 'a7c104',
    callsign: 'JBU1042',
    country: 'United States',
    longitude: -70.96,
    latitude: 42.37,
    altitude: 1450,
    on_ground: false,
    velocity: 118,
    true_track: 72,
    vertical_rate: 7.5,
    squawk: '2411',
    registration: 'N589JB',
    manufacturer: 'Airbus',
    model: 'A320',
    operator: 'JetBlue Airways',
    route: ['KBOS', 'KJFK'],
    trail: [
      [42.3656, -71.0096],
      [42.3675, -70.985],
      [42.37, -70.96],
    ],
  },
  {
    icao: 'a2d881',
    callsign: 'DAL418',
    country: 'United States',
    longitude: -71.26,
    latitude: 42.29,
    altitude: 1220,
    on_ground: false,
    velocity: 92,
    true_track: 58,
    vertical_rate: -4.8,
    squawk: '3104',
    registration: 'N374DA',
    manufacturer: 'Boeing',
    model: 'B738',
    operator: 'Delta Air Lines',
    route: ['KATL', 'KBOS'],
    trail: [
      [42.25, -71.35],
      [42.27, -71.31],
      [42.29, -71.26],
    ],
  },
  {
    icao: 'a90f22',
    callsign: 'UAL2190',
    country: 'United States',
    longitude: -71.82,
    latitude: 42.44,
    altitude: 9750,
    on_ground: false,
    velocity: 228,
    true_track: 265,
    vertical_rate: 0.2,
    squawk: '4522',
    registration: 'N27251',
    manufacturer: 'Boeing',
    model: 'B39M',
    operator: 'United Airlines',
    route: ['KBOS', 'KORD'],
    trail: [
      [42.45, -71.55],
      [42.445, -71.68],
      [42.44, -71.82],
    ],
  },
  {
    icao: 'a51e90',
    callsign: 'KAP703',
    country: 'United States',
    longitude: -70.34,
    latitude: 41.58,
    altitude: 1850,
    on_ground: false,
    velocity: 78,
    true_track: 155,
    vertical_rate: -0.5,
    squawk: '1200',
    registration: 'N402CA',
    manufacturer: 'Tecnam',
    model: 'P2012',
    operator: 'Cape Air',
    route: ['KBOS', 'KACK'],
    trail: [
      [41.72, -70.44],
      [41.65, -70.39],
      [41.58, -70.34],
    ],
  },
  {
    icao: 'a04b77',
    callsign: 'AAL1790',
    country: 'United States',
    longitude: -71.012,
    latitude: 42.364,
    altitude: 0,
    on_ground: true,
    velocity: 6,
    true_track: 40,
    vertical_rate: 0,
    squawk: '0512',
    registration: 'N914AN',
    manufacturer: 'Airbus',
    model: 'A321',
    operator: 'American Airlines',
    route: ['KCLT', 'KBOS'],
    trail: [[42.364, -71.012]],
  },
];

/**
 * Categorize a flight into Taking Off, Landing, In Air, or Landed.
 */
export function categorizeFlight(flight) {
  if (flight.on_ground) return 'Landed';
  if (flight.altitude < 2000 && flight.vertical_rate > 2) return 'Taking Off';
  if (flight.altitude < 2000 && flight.vertical_rate < -2) return 'Landing';
  return 'In Air';
}

/**
 * Filter flights by category and optional callsign/operator search query.
 */
export function filterFlightsByCategory(flights, category, searchQuery = '') {
  const query = searchQuery.trim().toLowerCase();
  return flights.filter((f) => {
    if (query) {
      const matchesCallsign = Boolean(f.callsign && f.callsign.toLowerCase().includes(query));
      const matchesOperator = Boolean(f.operator && f.operator.toLowerCase().includes(query));
      if (!matchesCallsign && !matchesOperator) return false;
    }
    return categorizeFlight(f) === category;
  });
}

/**
 * Project a dead-reckoned latitude/longitude forward in time using velocity (m/s)
 * and true track (degrees clockwise from North).
 */
export function projectPosition(latitude, longitude, velocity, trueTrack, deltaSeconds) {
  if (!velocity || deltaSeconds <= 0) {
    return [latitude, longitude];
  }
  const distance = velocity * deltaSeconds;
  const headingRad = (trueTrack * Math.PI) / 180;
  const dy = distance * Math.cos(headingRad);
  const dx = distance * Math.sin(headingRad);

  const dLat = dy / METERS_PER_DEG_LAT;
  const cosLat = Math.cos((latitude * Math.PI) / 180);
  const dLon = cosLat !== 0 ? dx / (METERS_PER_DEG_LAT * cosLat) : 0;

  return [latitude + dLat, longitude + dLon];
}

/**
 * Resolve the WebSocket URL from Vite env vars or browser location.
 */
export function resolveWebSocketUrl({ wsUrl, apiBaseUrl, location } = {}) {
  if (wsUrl && wsUrl.trim()) {
    return wsUrl.trim();
  }
  if (apiBaseUrl && apiBaseUrl.trim()) {
    const normalized = apiBaseUrl.trim().replace(/\/+$/, '');
    if (normalized.startsWith('https://')) {
      return `${normalized.replace(/^https:\/\//, 'wss://')}/ws`;
    }
    if (normalized.startsWith('http://')) {
      return `${normalized.replace(/^http:\/\//, 'ws://')}/ws`;
    }
    return normalized;
  }
  if (location && location.host) {
    if (location.port === '5173') {
      return 'ws://localhost:8000/ws';
    }
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${protocol}//${location.host}/ws`;
  }
  return 'ws://localhost:8000/ws';
}

export function formatAltitudeFeet(altitudeMeters) {
  return altitudeMeters != null ? `${Math.round(altitudeMeters * METERS_TO_FEET)} ft` : 'N/A';
}

export function formatSpeedKnots(velocityMps) {
  return velocityMps != null ? `${Math.round(velocityMps * MPS_TO_KNOTS)} kts` : 'N/A';
}
