import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEMO_FLIGHTS,
  categorizeFlight,
  filterFlightsByCategory,
  formatAltitudeFeet,
  formatSpeedKnots,
  projectPosition,
  resolveWebSocketUrl,
} from './flightUtils.js';

test('categorizeFlight classifies Taking Off, Landing, In Air, and Landed accurately', () => {
  assert.equal(categorizeFlight({ on_ground: true, altitude: 0, vertical_rate: 0 }), 'Landed');
  assert.equal(categorizeFlight({ on_ground: false, altitude: 1200, vertical_rate: 5 }), 'Taking Off');
  assert.equal(categorizeFlight({ on_ground: false, altitude: 1200, vertical_rate: -4 }), 'Landing');
  assert.equal(categorizeFlight({ on_ground: false, altitude: 9000, vertical_rate: 0 }), 'In Air');
  assert.equal(categorizeFlight({ on_ground: false, altitude: 3000, vertical_rate: 6 }), 'In Air');
});

test('filterFlightsByCategory filters by category and case-insensitive search query', () => {
  const takingOff = filterFlightsByCategory(DEMO_FLIGHTS, 'Taking Off');
  assert.equal(takingOff.length, 1);
  assert.equal(takingOff[0].callsign, 'JBU1042');

  const jetblueSearch = filterFlightsByCategory(DEMO_FLIGHTS, 'Taking Off', 'jetblue');
  assert.equal(jetblueSearch.length, 1);

  const nonMatch = filterFlightsByCategory(DEMO_FLIGHTS, 'Taking Off', 'delta');
  assert.equal(nonMatch.length, 0);
});

test('projectPosition advances dead-reckoning coordinates along heading', () => {
  // Heading 0 deg (due North) at 111.32 m/s for 10s = +0.01 deg latitude
  const [latNorth, lonNorth] = projectPosition(42.0, -71.0, 111.32, 0, 10);
  assert.ok(Math.abs(latNorth - 42.01) < 1e-6);
  assert.ok(Math.abs(lonNorth - -71.0) < 1e-6);

  // Heading 90 deg (due East) increases longitude
  const [latEast, lonEast] = projectPosition(42.0, -71.0, 100, 90, 10);
  assert.ok(Math.abs(latEast - 42.0) < 1e-6);
  assert.ok(lonEast > -71.0);

  // Zero velocity leaves coordinates unchanged
  assert.deepEqual(projectPosition(42.0, -71.0, 0, 90, 10), [42.0, -71.0]);
});

test('resolveWebSocketUrl respects env overrides and reverse-proxy defaults', () => {
  assert.equal(
    resolveWebSocketUrl({ wsUrl: 'wss://radar.example.com/ws' }),
    'wss://radar.example.com/ws',
  );
  assert.equal(
    resolveWebSocketUrl({ apiBaseUrl: 'https://api.example.com/' }),
    'wss://api.example.com/ws',
  );
  assert.equal(
    resolveWebSocketUrl({ apiBaseUrl: 'http://127.0.0.1:8000' }),
    'ws://127.0.0.1:8000/ws',
  );
  assert.equal(
    resolveWebSocketUrl({ location: { protocol: 'http:', host: 'localhost:5173', port: '5173' } }),
    'ws://localhost:8000/ws',
  );
  assert.equal(
    resolveWebSocketUrl({ location: { protocol: 'https:', host: 'tracker.local', port: '' } }),
    'wss://tracker.local/ws',
  );
});

test('unit formatting helpers convert SI metrics cleanly', () => {
  assert.equal(formatAltitudeFeet(1000), '3281 ft');
  assert.equal(formatAltitudeFeet(null), 'N/A');
  assert.equal(formatSpeedKnots(100), '194 kts');
  assert.equal(formatSpeedKnots(undefined), 'N/A');
});
