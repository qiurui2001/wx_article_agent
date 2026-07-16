const Cel = window.Cel || {};

(function() {
  const DB_NAME = 'celender';
  const DB_VERSION = 1;
  let db = null;

  function promisify(req) {
    return new Promise((resolve, reject) => {
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function openDB() {
    if (db) return db;
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (e) => {
        const d = e.target.result;
        if (!d.objectStoreNames.contains('events')) {
          const s = d.createObjectStore('events', { keyPath: 'id', autoIncrement: true });
          s.createIndex('date', 'date', { unique: false });
        }
        if (!d.objectStoreNames.contains('diary')) {
          const s = d.createObjectStore('diary', { keyPath: 'id', autoIncrement: true });
          s.createIndex('date', 'date', { unique: true });
        }
        if (!d.objectStoreNames.contains('habits')) {
          d.createObjectStore('habits', { keyPath: 'id', autoIncrement: true });
        }
        if (!d.objectStoreNames.contains('habit_logs')) {
          const s = d.createObjectStore('habit_logs', { keyPath: 'id', autoIncrement: true });
          s.createIndex('date', 'date', { unique: false });
          s.createIndex('dh', ['date', 'habitId'], { unique: true });
        }
      };
      req.onsuccess = (e) => {
        db = e.target.result;
        resolve(db);
      };
      req.onerror = (e) => reject(e.target.error);
    });
  }

  function tx(store, mode) {
    const t = db.transaction(store, mode);
    return t.objectStore(store);
  }

  /* ── Events ── */
  async function addEvent(e) {
    await openDB();
    const id = await promisify(tx('events', 'readwrite').add({
      title: e.title, date: e.date, startTime: e.startTime || '',
      endTime: e.endTime || '', description: e.description || '',
      color: e.color || '#3b82f6', createdAt: Date.now()
    }));
    return await promisify(tx('events', 'readonly').get(id));
  }

  async function getEventsForDate(date) {
    await openDB();
    return promisify(tx('events', 'readonly').index('date').getAll(date));
  }

  async function getEventsForRange(start, end) {
    await openDB();
    return promisify(tx('events', 'readonly').index('date').getAll(IDBKeyRange.bound(start, end)));
  }

  async function getAllEvents() {
    await openDB();
    return promisify(tx('events', 'readonly').getAll());
  }

  async function updateEvent(id, data) {
    await openDB();
    const existing = await promisify(tx('events', 'readonly').get(id));
    if (!existing) throw new Error('Event not found');
    const updated = { ...existing, ...data, id };
    await promisify(tx('events', 'readwrite').put(updated));
    return updated;
  }

  async function deleteEvent(id) {
    await openDB();
    await promisify(tx('events', 'readwrite').delete(id));
  }

  async function getEventsGroupedByDate(start, end) {
    const list = await getEventsForRange(start, end);
    const map = {};
    list.forEach(e => { if (!map[e.date]) map[e.date] = []; map[e.date].push(e); });
    return map;
  }

  /* ── Diary ── */
  async function getDiaryForDate(date) {
    await openDB();
    const list = await promisify(tx('diary', 'readonly').index('date').getAll(date));
    return list[0] || null;
  }

  async function saveDiary(date, title, content, mood) {
    await openDB();
    const existing = await getDiaryForDate(date);
    if (existing) {
      const updated = { ...existing, title, content, mood: mood || '', updatedAt: Date.now() };
      await promisify(tx('diary', 'readwrite').put(updated));
      return updated;
    } else {
      const id = await promisify(tx('diary', 'readwrite').add({
        date, title, content, mood: mood || '', createdAt: Date.now(), updatedAt: Date.now()
      }));
      return await promisify(tx('diary', 'readonly').get(id));
    }
  }

  async function deleteDiary(date) {
    await openDB();
    const d = await getDiaryForDate(date);
    if (d) await promisify(tx('diary', 'readwrite').delete(d.id));
  }

  async function getDiariesInRange(start, end) {
    await openDB();
    return promisify(tx('diary', 'readonly').index('date').getAll(IDBKeyRange.bound(start, end)));
  }

  /* ── Habits ── */
  async function getHabits() {
    await openDB();
    return promisify(tx('habits', 'readonly').getAll());
  }

  async function addHabit(name, color) {
    await openDB();
    const id = await promisify(tx('habits', 'readwrite').add({
      name, color: color || '#10b981', active: true, createdAt: Date.now()
    }));
    return await promisify(tx('habits', 'readonly').get(id));
  }

  async function updateHabit(id, data) {
    await openDB();
    const h = await promisify(tx('habits', 'readonly').get(id));
    if (!h) throw new Error('Habit not found');
    await promisify(tx('habits', 'readwrite').put({ ...h, ...data, id }));
  }

  async function deleteHabit(id) {
    await openDB();
    await promisify(tx('habits', 'readwrite').delete(id));
    const logs = await promisify(tx('habit_logs', 'readonly').index('dh').getAll());
    for (const l of logs) {
      if (l.habitId === id) await promisify(tx('habit_logs', 'readwrite').delete(l.id));
    }
  }

  /* ── Habit Logs ── */
  async function getHabitLogsForDate(date) {
    await openDB();
    return promisify(tx('habit_logs', 'readonly').index('date').getAll(date));
  }

  async function toggleHabitLog(date, habitId, done) {
    await openDB();
    if (done) {
      await promisify(tx('habit_logs', 'readwrite').add({ date, habitId, createdAt: Date.now() }));
    } else {
      const logs = await promisify(tx('habit_logs', 'readonly').index('dh').getAll([date, habitId]));
      for (const l of logs) await promisify(tx('habit_logs', 'readwrite').delete(l.id));
    }
  }

  async function getHabitLogsForRange(start, end) {
    await openDB();
    return promisify(tx('habit_logs', 'readonly').index('date').getAll(IDBKeyRange.bound(start, end)));
  }

  Cel.db = {
    openDB,
    events: { add: addEvent, getByDate: getEventsForDate, getByRange: getEventsForRange,
              getAll: getAllEvents, update: updateEvent, delete: deleteEvent,
              groupedByDate: getEventsGroupedByDate },
    diary: { getByDate: getDiaryForDate, save: saveDiary, delete: deleteDiary,
             getByRange: getDiariesInRange },
    habits: { getAll: getHabits, add: addHabit, update: updateHabit, delete: deleteHabit },
    habitLogs: { getByDate: getHabitLogsForDate, toggle: toggleHabitLog,
                 getByRange: getHabitLogsForRange }
  };
})();
