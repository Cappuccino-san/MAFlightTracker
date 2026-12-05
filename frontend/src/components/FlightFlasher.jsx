import { useState, useEffect, useRef } from 'react';
import { PlaneTakeoff } from 'lucide-react';

export default function FlightFlasher({ flights }) {
  const [alerts, setAlerts] = useState([]);
  const seenIcaosRef = useRef(new Set());

  useEffect(() => {
    if (flights.length === 0) return;

    const newFlights = [];
    for (const flight of flights) {
      if (!seenIcaosRef.current.has(flight.icao)) {
        seenIcaosRef.current.add(flight.icao);
        newFlights.push(flight);
      }
    }

    if (newFlights.length === 0) return;

    const timestamp = Date.now();
    const newAlerts = newFlights.map((f) => ({
      id: `${f.icao}-${timestamp}`,
      flight: f,
    }));

    const addTimer = setTimeout(() => {
      setAlerts((prev) => [...prev, ...newAlerts]);
    }, 0);

    const clearTimer = setTimeout(() => {
      setAlerts((prev) => prev.filter((a) => !newAlerts.some((na) => na.id === a.id)));
    }, 5000);

    return () => {
      clearTimeout(addTimer);
      clearTimeout(clearTimer);
    };
  }, [flights]);

  if (alerts.length === 0) return null;

  return (
    <div className="absolute top-4 right-4 z-[1000] flex flex-col gap-2 pointer-events-none">
      {alerts.map((alert) => (
        <div
          key={alert.id}
          className="bg-gray-900 border border-blue-500 rounded-lg p-3 shadow-lg shadow-blue-500/20 text-white flex items-center gap-3 animate-pulse"
        >
          <div className="bg-blue-500/20 p-2 rounded-full">
            <PlaneTakeoff className="w-6 h-6 text-blue-400" />
          </div>
          <div>
            <div className="font-bold text-sm">New Aircraft Detected</div>
            <div className="text-xs text-gray-300">
              {alert.flight.callsign} | Alt:{' '}
              {alert.flight.altitude ? `${Math.round(alert.flight.altitude)}m` : 'N/A'} | Spd:{' '}
              {alert.flight.velocity ? `${Math.round(alert.flight.velocity)}m/s` : 'N/A'}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
