// Offline queue: every reading is saved on the phone FIRST and removed only after
// the server has answered. So nothing is lost when the internet drops.
const KEY = "gps-queue";
const LIMIT = 5000; // about 7 hours of readings
let memory = [];    // used if the browser blocks localStorage

export function readQueue() {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || [];
  } catch {
    return memory;
  }
}

function writeQueue(items) {
  memory = items;
  try {
    localStorage.setItem(KEY, JSON.stringify(items));
  } catch {
    /* storage full or blocked: the memory copy is still there */
  }
}

export function enqueue(reading) {
  writeQueue([...readQueue(), reading].slice(-LIMIT));
}

export function remove(reading) {
  writeQueue(readQueue().filter(
    (r) => !(r.bus_id === reading.bus_id && r.timestamp === reading.timestamp)));
}
