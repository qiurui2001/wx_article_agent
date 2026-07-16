Cel.util = {
  esc(s) {
    if (!s) return '';
    const d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
  },

  pad(n) { return String(n).padStart(2, '0'); },

  formatDate(d) { return `${d.getFullYear()}-${Cel.util.pad(d.getMonth()+1)}-${Cel.util.pad(d.getDate())}`; },

  todayStr() { return Cel.util.formatDate(new Date()); },

  MONTHS: ['January','February','March','April','May','June','July','August','September','October','November','December'],
  WEEKDAYS: ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],

  formatDisplayDate(dateStr) {
    const d = new Date(dateStr + 'T00:00:00');
    return `${Cel.util.WEEKDAYS[d.getDay()]}, ${Cel.util.MONTHS[d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`;
  },

  getDaysInMonth(year, month) {
    return new Date(year, month + 1, 0).getDate();
  }
};

Cel.calendar = {
  currentDate: new Date(),
  view: 'month',

  async render() {
    const year = this.currentDate.getFullYear();
    const month = this.currentDate.getMonth();
    document.getElementById('monthLabel').textContent = `${Cel.util.MONTHS[month]} ${year}`;

    if (this.view === 'month') await this.renderMonth(year, month);
    else if (this.view === 'week') await this.renderWeek(year, month);
  },

  async renderMonth(year, month) {
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = Cel.util.getDaysInMonth(year, month);
    const daysInPrevMonth = Cel.util.getDaysInMonth(month === 0 ? year - 1 : year, month === 0 ? 11 : month - 1);

    const startDate = `${year}-${Cel.util.pad(month+1)}-01`;
    const endDate = `${year}-${Cel.util.pad(month+1)}-${Cel.util.pad(daysInMonth)}`;
    const pluginData = await Cel.registry.preloadRange(startDate, endDate);

    // Also preload adjacent months for accurate cell rendering
    const prevStart = `${month === 0 ? year-1 : year}-${Cel.util.pad(month === 0 ? 12 : month)}-${Cel.util.pad(daysInPrevMonth - firstDay + 2)}`;
    const prevEnd = `${month === 0 ? year-1 : year}-${Cel.util.pad(month === 0 ? 12 : month)}-${Cel.util.pad(daysInPrevMonth)}`;
    const prevData = await Cel.registry.preloadRange(prevStart, prevEnd);

    const nextMonth = month + 1 > 11 ? 0 : month + 1;
    const nextYear = month + 1 > 11 ? year + 1 : year;
    const totalCells = 42;
    const remaining = totalCells - (firstDay + daysInMonth);
    const nextEnd = `${nextYear}-${Cel.util.pad(nextMonth+1)}-${Cel.util.pad(remaining)}`;
    const nextData = remaining > 0 ? await Cel.registry.preloadRange(`${nextYear}-${Cel.util.pad(nextMonth+1)}-01`, nextEnd) : {};

    const today = Cel.util.todayStr();
    const grid = document.getElementById('daysGrid');
    let html = '';

    for (let i = firstDay - 1; i >= 0; i--) {
      const d = daysInPrevMonth - i;
      const m = month === 0 ? 12 : month;
      const y = month === 0 ? year - 1 : year;
      const dateStr = `${y}-${Cel.util.pad(m)}-${Cel.util.pad(d)}`;
      html += this.renderDayCell(d, dateStr, true, false, prevData);
    }

    for (let d = 1; d <= daysInMonth; d++) {
      const dateStr = `${year}-${Cel.util.pad(month+1)}-${Cel.util.pad(d)}`;
      html += this.renderDayCell(d, dateStr, false, dateStr === today, pluginData);
    }

    for (let d = 1; d <= remaining; d++) {
      const dateStr = `${nextYear}-${Cel.util.pad(nextMonth+1)}-${Cel.util.pad(d)}`;
      html += this.renderDayCell(d, dateStr, true, false, nextData);
    }

    grid.innerHTML = html;
  },

  async renderWeek(year, month) {
    const sel = Cel.app.selectedDate ? new Date(Cel.app.selectedDate + 'T00:00:00') : new Date();
    const dayOfWeek = sel.getDay();
    const weekStart = new Date(sel);
    weekStart.setDate(sel.getDate() - dayOfWeek);

    const weekEnd = new Date(weekStart);
    weekEnd.setDate(weekStart.getDate() + 6);

    const startDate = Cel.util.formatDate(weekStart);
    const endDate = Cel.util.formatDate(weekEnd);
    const pluginData = await Cel.registry.preloadRange(startDate, endDate);

    const today = Cel.util.todayStr();
    const grid = document.getElementById('daysGrid');
    let html = '';

    for (let i = 0; i < 7; i++) {
      const d = new Date(weekStart);
      d.setDate(weekStart.getDate() + i);
      const dateStr = Cel.util.formatDate(d);
      html += this.renderDayCell(d.getDate(), dateStr, false, dateStr === today, pluginData);
    }

    grid.innerHTML = html;
  },

  renderDayCell(dayNum, dateStr, isOtherMonth, isToday, pluginData) {
    const cls = ['day-cell'];
    if (isOtherMonth) cls.push('other-month');
    if (isToday) cls.push('today');
    if (Cel.app.selectedDate === dateStr) cls.push('selected');

    const cellHTML = Cel.registry.renderDayCell(dateStr, pluginData);

    return `<div class="${cls.join(' ')}" data-date="${dateStr}" onclick="Cel.app.selectDay('${dateStr}')">
      <div class="day-number">${dayNum}</div>
      <div class="day-events">${cellHTML}</div>
    </div>`;
  },

  goToday() {
    this.currentDate = new Date();
    Cel.app.selectedDate = Cel.util.todayStr();
    this.render();
    Cel.app.renderSidebar();
  },

  prevMonth() {
    this.currentDate.setMonth(this.currentDate.getMonth() - 1);
    this.currentDate = new Date(this.currentDate);
    this.render();
  },

  nextMonth() {
    this.currentDate.setMonth(this.currentDate.getMonth() + 1);
    this.currentDate = new Date(this.currentDate);
    this.render();
  },

  prevWeek() {
    this.currentDate.setDate(this.currentDate.getDate() - 7);
    this.currentDate = new Date(this.currentDate);
    this.render();
  },

  nextWeek() {
    this.currentDate.setDate(this.currentDate.getDate() + 7);
    this.currentDate = new Date(this.currentDate);
    this.render();
  },

  setView(view) {
    this.view = view;
    document.querySelectorAll('.view-btn').forEach(b => b.classList.toggle('active', b.dataset.view === view));
    this.render();
  }
};
