// Alerts the passenger while the page is open.
export async function askPermission() {
  try {
    if ("Notification" in window && Notification.permission === "default") {
      await Notification.requestPermission();
    }
  } catch { /* the on-screen message still works */ }
}

export async function notify(title, body) {
  navigator.vibrate?.([200, 100, 200]);
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  try {
    const worker = await navigator.serviceWorker?.getRegistration();
    if (worker) await worker.showNotification(title, { body, icon: "/icons/icon-192.png" });
    else new Notification(title, { body, icon: "/icons/icon-192.png" });
  } catch { /* some browsers do not allow it */ }
}
