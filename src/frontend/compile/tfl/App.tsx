import Entry from './entry.tsx';
import './App.css';
import { useState, useEffect } from 'react';

const RECONNECT_MS = 5000;

interface TflData {
  destination: string;
  time: number;
}

interface LineStatus {
  status: string;
  description: string;
}

/** Morning commute before noon, the way home after. */
function commute() {
  return new Date().getHours() < 12
    ? { station: 'edgware', direction: 'inbound' }
    : { station: "King's Cross St. Pancras", direction: 'outbound' };
}

/** Listen to a websocket, reconnecting if it drops. Returns a cleanup. */
function subscribe(path: string, onMessage: (data: string) => void) {
  let socket: WebSocket;
  let timer: number;
  const connect = () => {
    socket = new WebSocket(location.origin.replace('http', 'ws') + path);
    socket.onmessage = (event) => onMessage(event.data);
    socket.onclose = () => {
      timer = window.setTimeout(connect, RECONNECT_MS);
    };
  };
  connect();
  return () => {
    clearTimeout(timer);
    socket.onclose = null;
    socket.close();
  };
}

export function App() {
  const [{ station, direction }] = useState(commute);
  const [arrivals, setArrivals] = useState<TflData[]>([]);
  const [line, setLine] = useState<LineStatus>({
    status: 'Loading...',
    description: '',
  });

  useEffect(
    () => subscribe('/ws/status/northern', (data) => setLine(JSON.parse(data))),
    []
  );

  useEffect(
    () =>
      subscribe(
        `/ws/arrivals/${encodeURIComponent(station)}/northern/${direction}`,
        (data) => {
          // One JSON object per line; empty when there are no trains.
          const trains: TflData[] = data
            .split('\n')
            .filter(Boolean)
            .map((row) => JSON.parse(row));
          setArrivals(trains.sort((a, b) => a.time - b.time));
        }
      ),
    [station, direction]
  );

  return (
    <>
      <div>
        <p>
          Currently showing {station} {direction}
        </p>
        <span>{line.status}</span>
        <p>{line.description}</p>
      </div>
      <div>
        {arrivals.map((arrival, i) => (
          <Entry
            key={i}
            destination={arrival.destination}
            time={Math.floor(arrival.time / 60)}
          />
        ))}
      </div>
    </>
  );
}
