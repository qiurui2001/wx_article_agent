Cel.app = {
  selectedDate: null,
  activePlugin: 'events',
  _habitCache: [],

  async init() {
    await Cel.db.openDB();

    Cel.registry.register(Cel.plugins.events);
    Cel.registry.register(Cel.plugins.diary);
    Cel.registry.register(Cel.plugins.habits);

    this.selectedDate = Cel.util.todayStr();

    this.initTabs();
    this.initEventDelegation();
    await Cel.calendar.render();
    this.renderSidebar();
  },

  initTabs() {
    const plugins = Cel.registry.getAll();
    const tabsEl = document.getElementById('sidebarTabs');
    tabsEl.innerHTML = plugins.map(p => `
      <button class="tab-btn${this.activePlugin === p.id ? ' active' : ''}" data-plugin="${p.id}">
        ${p.icon} ${p.name}
      </button>
    `).join('');

    tabsEl.querySelectorAll('.tab-btn').forEach(btn => {
      btn.onclick = () => {
        this.activePlugin = btn.dataset.plugin;
        tabsEl.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        this.renderSidebar();
      };
    });
  },

  initEventDelegation() {
    document.getElementById('sidebarContent').addEventListener('click', async (e) => {
      const action = e.target.dataset.action;
      if (!action) return;
      const id = parseInt(e.target.dataset.id);

      if (action === 'edit-event') {
        this.showEventModal(id);
      } else if (action === 'del-event') {
        if (!confirm('Delete this event?')) return;
        await Cel.db.events.delete(id);
        this.refresh();
      }
    });
  },

  selectDay(dateStr) {
    this.selectedDate = dateStr;
    document.getElementById('sidebarDate').textContent = Cel.util.formatDisplayDate(dateStr);
    document.getElementById('eventDate').value = dateStr;
    Cel.calendar.render();
    this.renderSidebar();
  },

  async renderSidebar() {
    const date = this.selectedDate;
    if (!date) return;

    document.getElementById('sidebarDate').textContent = Cel.util.formatDisplayDate(date);
    const container = document.getElementById('sidebarContent');
    const plugin = Cel.registry.get(this.activePlugin);
    if (plugin) {
      await plugin.renderPanel(container, date);
    }
  },

  async refresh() {
    await Cel.calendar.render();
    await this.renderSidebar();
  },

  /* ── Event Modal ── */
  showEventModal(id) {
    const overlay = document.getElementById('eventModalOverlay');
    document.getElementById('eventModalTitle').textContent = id ? 'Edit Event' : 'New Event';
    document.getElementById('eventId').value = id || '';

    if (id) {
      (async () => {
        const ev = await Cel.db.events.getByDate(this.selectedDate).then(arr => arr.find(e => e.id === id));
        if (!ev) return;
        document.getElementById('eventTitle').value = ev.title;
        document.getElementById('eventDate').value = ev.date || this.selectedDate;
        document.getElementById('eventStart').value = ev.startTime || '';
        document.getElementById('eventEnd').value = ev.endTime || '';
        document.getElementById('eventDesc').value = ev.description || '';
        document.getElementById('eventColor').value = ev.color || '#3b82f6';
        document.getElementById('btnDeleteEvent').style.display = '';
        overlay.classList.add('open');
      })();
    } else {
      document.getElementById('eventTitle').value = '';
      document.getElementById('eventDate').value = this.selectedDate;
      document.getElementById('eventStart').value = '';
      document.getElementById('eventEnd').value = '';
      document.getElementById('eventDesc').value = '';
      document.getElementById('eventColor').value = '#3b82f6';
      document.getElementById('btnDeleteEvent').style.display = 'none';
      overlay.classList.add('open');
      document.getElementById('eventTitle').focus();
    }

    document.getElementById('saveEventBtn').onclick = async () => {
      const title = document.getElementById('eventTitle').value.trim();
      if (!title) return alert('Title is required');
      const data = {
        title,
        date: document.getElementById('eventDate').value,
        startTime: document.getElementById('eventStart').value,
        endTime: document.getElementById('eventEnd').value,
        description: document.getElementById('eventDesc').value.trim(),
        color: document.getElementById('eventColor').value
      };
      if (id) {
        await Cel.db.events.update(id, data);
      } else {
        await Cel.db.events.add(data);
      }
      overlay.classList.remove('open');
      this.refresh();
    };

    document.getElementById('btnDeleteEvent').onclick = async () => {
      if (!confirm('Delete this event?')) return;
      await Cel.db.events.delete(id);
      overlay.classList.remove('open');
      this.refresh();
    };
  },

  closeEventModal() {
    document.getElementById('eventModalOverlay').classList.remove('open');
  }
};

document.addEventListener('DOMContentLoaded', () => Cel.app.init());
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') Cel.app.closeEventModal(); });
