Cel.plugins.events = {
  id: 'events',
  name: 'Events',
  icon: '\u{1F4C5}',

  async fetchRange(start, end) {
    return Cel.db.events.groupedByDate(start, end);
  },

  renderCellHTML(date, data) {
    const list = data ? (data[date] || []) : [];
    if (!list.length) return '';
    let h = '';
    list.slice(0, 3).forEach(e => {
      h += `<div class="day-dot" style="background:${e.color}" title="${Cel.util.esc(e.title)}">${Cel.util.esc(e.title)}</div>`;
    });
    if (list.length > 3) h += `<div class="day-more">+${list.length - 3}</div>`;
    return h;
  },

  async renderPanel(container, date) {
    const events = await Cel.db.events.getByDate(date);
    if (!events.length) {
      container.innerHTML = `<p class="empty-hint">No events</p>`;
      return;
    }
    container.innerHTML = events.map(e => `
      <div class="event-card" data-event-id="${e.id}" style="border-left:3px solid ${e.color}">
        <div class="event-card-title">${Cel.util.esc(e.title)}</div>
        <div class="event-card-time">${e.startTime ? e.startTime + (e.endTime ? ' - ' + e.endTime : '') : 'All day'}</div>
        ${e.description ? `<div class="event-card-desc">${Cel.util.esc(e.description)}</div>` : ''}
        <div class="event-card-actions">
          <button class="btn-sm" data-action="edit-event" data-id="${e.id}">Edit</button>
          <button class="btn-sm btn-sm-danger" data-action="del-event" data-id="${e.id}">Delete</button>
        </div>
      </div>
    `).join('');
  }
};
