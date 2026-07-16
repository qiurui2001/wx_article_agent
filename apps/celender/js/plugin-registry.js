const Cel = window.Cel || {};
Cel.plugins = {};
Cel.registry = {
  _plugins: [],
  _byId: {},

  register(plugin) {
    this._plugins.push(plugin);
    this._byId[plugin.id] = plugin;
  },

  getAll() {
    return this._plugins;
  },

  get(id) {
    return this._byId[id];
  },

  unregister(id) {
    this._plugins = this._plugins.filter(p => p.id !== id);
    delete this._byId[id];
  },

  async preloadRange(startDate, endDate) {
    const data = {};
    for (const p of this._plugins) {
      data[p.id] = await p.fetchRange(startDate, endDate);
    }
    return data;
  },

  renderDayCell(date, pluginData) {
    let html = '';
    for (const p of this._plugins) {
      const d = pluginData ? pluginData[p.id] : null;
      html += p.renderCellHTML(date, d);
    }
    return html;
  }
};
