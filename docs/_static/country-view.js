/* Shows one country in a chart loaded with ?country=<ISO3>. conf.py writes window.COUNTRY_VIEWS
   (common/country_views.py) and this file into every chart that covers a country with a page, and
   sends the chart's first draw through countryPlot(). Without ?country= the chart is unchanged. */
(function () {
  var iso = new URLSearchParams(location.search).get('country');
  var view = iso && (window.COUNTRY_VIEWS || {})[iso];
  var GREY = '#c9ccd1', ACCENT = '#d1495b';

  // A chart page with its own country picker reads the hash.
  if (view && view.m === 'profile' && !location.hash) history.replaceState(null, '', location.search + '#' + iso);

  // The country-comparison matrix: one column.
  window.countryMatrix = function (D) {
    if (view && view.m === 'matrix') D.countries = D.countries.filter(function (c) { return c.iso === iso; });
    return D;
  };

  // Trend arrows: the other countries grey and unlabelled, drawn first.
  window.countrySeries = function (P) {
    if (!view || view.m !== 'series') return P;
    var own = [], rest = [];
    P.series.forEach(function (s, i) {
      if (view.s.indexOf(i) >= 0) { s.hidden = false; s.color = strong(s.color); own.push(s); }
      else { s.color = '#dfe1e5'; s.label = ' '; rest.push(s); }
    });
    P.series = rest.concat(own);
    return P;
  };

  // A country drawn in grey or see-through in the original wouldn't stand out here.
  function strong(color) {
    var c = /^#([0-9a-f]{6})$/i.exec(color || ''), rgb = null;
    if (c) rgb = [0, 2, 4].map(function (k) { return parseInt(c[1].substr(k, 2), 16); });
    else if ((c = /^rgba?\(([^)]*)\)/.exec(color || ''))) rgb = c[1].split(',').slice(0, 3).map(Number);
    if (!rgb) return color;
    var hi = Math.max.apply(null, rgb), lo = Math.min.apply(null, rgb);
    return hi > 60 && hi - lo < 30 ? ACCENT : 'rgb(' + rgb.join(',') + ')';
  }

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function count(t) {
    var n = 0;
    ['x', 'y', 'text', 'customdata'].forEach(function (k) {
      var v = t[k];
      if (Array.isArray(v)) n = Math.max(n, v.length);
      else if (v && v.shape) n = Math.max(n, +String(v.shape).split(',')[0]);
    });
    return n;
  }

  // Menu buttons address traces by position and axes by name: keep to those that are left.
  function trimButton(b, keep, total, gone) {
    var args = b.args || [];
    [0, 1].forEach(function (k) {
      var o = args[k];
      if (!o || typeof o !== 'object' || Array.isArray(o)) return;
      Object.keys(o).forEach(function (key) {
        var axis = /^([xy]axis\d*)(\.|$)/.exec(key);
        if (axis && gone(axis[1])) delete o[key];
        else if (Array.isArray(o[key]) && o[key].length === total && total > 1) {
          o[key] = keep.map(function (i) { return o[key][i]; });
        }
        if (key === 'annotations' || key === 'shapes') delete o[key];
      });
    });
    var idx = b.method === 'update' ? 2 : b.method === 'restyle' ? 1 : -1;
    if (idx > 0 && Array.isArray(args[idx])) {
      args[idx] = args[idx].map(function (i) { return keep.indexOf(i); }).filter(function (i) { return i >= 0; });
    }
  }

  function panels(data, layout) {
    var order = view.stubs.concat(view.tr), names = Object.keys(view.dom);
    var first = data[view.tr[0]];
    var axisOf = function (ref, l) { return l + 'axis' + (ref || l).slice(1); };
    var kept = {};
    var seen = {}, had = {};
    order.forEach(function (i) { var t = data[i]; if (t.showlegend !== false) had[t.legendgroup || t.name] = true; });
    var out = order.map(function (i) {
      var t = data[i];
      if (view.stubs.indexOf(i) >= 0) { t.xaxis = first.xaxis; t.yaxis = first.yaxis; }
      kept[axisOf(t.xaxis, 'x')] = kept[axisOf(t.yaxis, 'y')] = true;
      return t;
    });
    // The legend entry of a group may have been on a panel that is gone.
    data.forEach(function (t) {
      var g = t.legendgroup || t.name;
      if (g && t.showlegend === true && !had[g] && !seen[g]) seen[g] = t.name || g;
    });
    out.forEach(function (t) {
      var g = t.legendgroup || t.name;
      if (seen[g]) { t.showlegend = true; t.name = seen[g]; delete seen[g]; }
    });
    var gone = function (k) { return !kept[k]; };
    var source = clone(layout);
    Object.keys(layout).forEach(function (k) {
      if (!/^[xy]axis\d*$/.test(k)) return;
      if (gone(k)) { delete layout[k]; return; }
      var ax = layout[k];
      var m = ax.matches && axisOf(ax.matches, k[0]);
      if (m && gone(m)) {
        var from = source[m] || {};
        ['range', 'type', 'title', 'ticksuffix', 'tickformat', 'dtick', 'tick0', 'tickvals', 'ticktext'].forEach(function (p) {
          if (ax[p] === undefined && from[p] !== undefined) ax[p] = from[p];
        });
        delete ax.matches;
      }
      if (ax.scaleanchor && gone(axisOf(ax.scaleanchor, ax.scaleanchor[0]))) delete ax.scaleanchor;
      if (ax.anchor && ax.anchor !== 'free' && gone(axisOf(ax.anchor, ax.anchor[0]))) delete ax.anchor;
      if (names.indexOf(k) >= 0 && !ax.overlaying) ax.domain = view.dom[k];
      // Inner panels had their tick labels removed because a neighbour showed them.
      if (ax.visible !== false && !ax.overlaying) {
        var d = view.dom[k] || [0, 1];
        if (k[0] === 'x' ? true : d) ax.showticklabels = true;
      }
      ax.automargin = true;
      if (ax.tickfont) ax.tickfont.size = Math.max(11, ax.tickfont.size || 11);
    });
    layout.annotations = view.ann.map(function (i) { return layout.annotations[i]; }).concat(view.extra);
    layout.shapes = (layout.shapes || []).filter(function (s) {
      return [[s.xref, 'x'], [s.yref, 'y']].every(function (r) {
        var ref = (r[0] || r[1]).split(' ')[0];
        return ref === 'paper' ? false : kept[axisOf(ref, r[1])];
      });
    });
    (layout.updatemenus || []).forEach(function (m) {
      (m.buttons || []).forEach(function (b) { trimButton(b, order, data.length, gone); });
    });
    layout.height = view.h;
    layout.margin = Object.assign({l: 60, r: 30, b: 50}, layout.margin || {}, {t: 100});
    // Room above for the title, panel headings and buttons; the legend goes below the plot.
    var text = (layout.title && (layout.title.text || layout.title)) || '';
    var lines = text ? String(text).split('<br>').length : 0;
    var heads = view.extra.reduce(function (n, a) { return Math.max(n, a.text.split('<br>').length); }, 0);
    var menus = (layout.updatemenus || []).length;
    layout.margin.t = 18 + 22 * lines + 17 * heads + (menus ? 38 : 0);
    layout.margin.b = 85;
    var plotH = view.h - layout.margin.t - layout.margin.b;
    if (!layout.legend || layout.legend.orientation === 'h' || layout.legend.x === undefined || layout.legend.x <= 1) {
      layout.legend = Object.assign({}, layout.legend, {orientation: 'h', x: 0, xanchor: 'left', y: -45 / plotH, yanchor: 'top', yref: 'paper'});
    }
    (layout.updatemenus || []).forEach(function (m) { m.x = 0; m.xanchor = 'left'; m.y = 1 + (17 * heads + 6) / plotH; m.yanchor = 'bottom'; });
    if (lines) layout.title = Object.assign({}, typeof layout.title === 'object' ? layout.title : {text: text}, {yref: 'container', y: 1 - (lines > 1 ? 22 : 8) / view.h, yanchor: 'top'});
    if (lines) delete layout.title.pad;
    return out;
  }

  // Fade colours rather than whole traces, so the grey ones stay as context.
  function fade(t) {
    t.opacity = 0.45;
    t.line = Object.assign({}, t.line, {color: GREY});
    if (t.type === 'bar' || t.marker) t.marker = Object.assign({}, t.marker, {color: GREY, showscale: false});
    if (t.textfont) t.textfont.color = GREY;
    if (t.error_x) t.error_x.color = GREY;
    if (t.error_y) t.error_y.color = GREY;
    t.showlegend = false;
  }
  function mark(data, layout) {
    var bold = {};
    view.other.concat(view.fade).forEach(function (i) { fade(data[i]); });
    Object.keys(view.pts).forEach(function (i) {
      var t = data[i], on = {}, n = Math.max(count(t), 1);
      view.pts[i].forEach(function (j) { on[j] = true; n = Math.max(n, j + 1); });
      var each = function (a, b) { return Array.from({length: n}, function (_, j) { return on[j] ? a : b; }); };
      t.marker = Object.assign({}, t.marker, {opacity: each(1, 0.22)});
      if (/text/.test(t.mode || '')) {
        var c = t.textfont && typeof t.textfont.color === 'string' ? t.textfont.color : '#1f2328';
        t.textfont = Object.assign({}, t.textfont, {color: each(c, GREY)});
      }
      ['x', 'y'].forEach(function (k) {
        if (!Array.isArray(t[k])) return;
        view.pts[i].forEach(function (j) {
          if (typeof t[k][j] === 'string' && isNaN(+t[k][j]) && !/^\d{4}-/.test(t[k][j])) bold[t[k][j]] = true;
        });
      });
    });
    // The country's own row label in bold, wherever it is a category.
    var embolden = function (v) { return bold[v] && !/^<b>/.test(v) ? '<b>' + v + '</b>' : v; };
    data.forEach(function (t) {
      ['x', 'y'].forEach(function (k) { if (Array.isArray(t[k])) t[k] = t[k].map(function (v) { return typeof v === 'string' ? embolden(v) : v; }); });
    });
    Object.keys(layout).forEach(function (k) {
      if (/^[xy]axis\d*$/.test(k) && Array.isArray(layout[k].categoryarray)) layout[k].categoryarray = layout[k].categoryarray.map(embolden);
    });
    view.own.forEach(function (i) {
      var t = data[i];
      if (t.visible === 'legendonly') t.visible = true;
      if (t.opacity !== undefined && t.opacity < 0.9) t.opacity = 1;
      if (t.line) { t.line.width = Math.max(2.5, t.line.width || 2); t.line.color = strong(t.line.color); }
      // On top of the grey ones. Not by reordering: a chart's own script finds traces by position.
      if (!t.type || t.type === 'scatter') t.zorder = 5;
    });
    view.ann.forEach(function (i) { layout.annotations[i].opacity = 0.35; });
    return data;
  }

  // A menu that lists countries: this country's buttons only, starting on the first.
  function menu(layout) {
    var start = [];
    Object.keys(view.menus).forEach(function (m) {
      var u = layout.updatemenus[m];
      u.buttons = view.menus[m].map(function (j) { return u.buttons[j]; });
      u.active = 0;
      if (u.buttons.length === 1) u.visible = false;
      start.push(u.buttons[0]);
    });
    return start;
  }

  // A chart with a checklist of countries: tick this one only.
  function tick(names) {
    var boxes = Array.from(document.querySelectorAll('input[type=checkbox]')).filter(function (b) { return names.indexOf(b.value) >= 0; });
    if (!boxes.length) return;
    Array.from(document.querySelectorAll('input[type=checkbox]:checked')).forEach(function (b) { if (names.indexOf(b.value) < 0) b.click(); });
    if (!boxes.some(function (b) { return b.checked; })) boxes[0].click();
    var gd = document.querySelector('.js-plotly-plot');
    var i = gd.data.findIndex(function (t) { return t.name === boxes[0].value; });
    if (i >= 0) Plotly.restyle(gd, {'line.color': ACCENT, 'marker.color': ACCENT}, [i]);
    // Not scrollIntoView(), which would also scroll the page this chart is embedded in.
    var list = boxes[0].parentElement;
    while (list && list.scrollHeight <= list.clientHeight + 1) list = list.parentElement;
    if (list && list !== document.documentElement) {
      list.scrollTop += boxes[0].getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 2;
    }
  }

  // A chart whose own script redraws every line alike, with a threshold that may hide this country's.
  function keepBold() {
    var slider = document.getElementById('threshold-slider'), gd = document.querySelector('.js-plotly-plot');
    if (!slider || !gd) return;
    var bold = function () {
      var thin = view.own.filter(function (i) { return hasData(gd.data[i].y) && (gd.data[i].line || {}).width !== 3; });
      if (thin.length) Plotly.restyle(gd, {'line.width': 3, 'line.color': ACCENT, opacity: 1}, thin);
    };
    while (!view.own.some(function (i) { return hasData(gd.data[i].y) && count(gd.data[i]) >= 5; }) && +slider.value < +slider.max) {
      slider.value = +slider.value + 0.1;
      slider.dispatchEvent(new Event('input', {bubbles: true}));
    }
    gd.on('plotly_restyle', function () { setTimeout(bold, 0); });
    bold();
  }

  // A menu (such as age groups) can start on a choice this country has no data for: use the nearest it has.
  function hasData(v) { return !!v && (Array.isArray(v) ? v.some(function (x) { return x !== null; }) : !!v.bdata); }
  function nearest(data, layout) {
    var own = view.own, m = (layout.updatemenus || [])[0];
    if (!m || !own.length || own.some(function (i) { return hasData(data[i].y); })) return null;
    var at = m.active || 0, best = null;
    (m.buttons || []).forEach(function (b, j) {
      var y = b.args && b.args[0] && b.args[0].y;
      if (!Array.isArray(y) || y.length !== data.length || !own.some(function (i) { return hasData(y[i]); })) return;
      if (best === null || Math.abs(j - at) < Math.abs(best - at)) best = j;
    });
    return best;
  }

  window.countryPlot = function (gd, data, layout, config) {
    var plot = function (d) { return Plotly.newPlot(gd, d, layout, config); };
    if (!view) return plot(data);
    // The other countries are here already.
    if (layout.title && layout.title.text) {
      layout.title.text = layout.title.text.replace(/\s*\(click names to add countries\)/i, '').replace(/^Click country names to add or remove$/i, '');
    }
    try {
      if (view.m === 'panels') return plot(panels(data, layout));
      if (view.m === 'mark') {
        var names = view.own.map(function (i) { return data[i].name; });
        window.addEventListener('load', function () { setTimeout(function () { tick(names); keepBold(); }, 0); });
        var near = nearest(data, layout);
        return plot(mark(data, layout)).then(function (el) {
          if (near === null) return el;
          var b = layout.updatemenus[0].buttons[near], args = clone(b.args);
          return Plotly.update(el, args[0], Object.assign({}, args[1], {'updatemenus[0].active': near}));
        });
      }
      if (view.m === 'menu') {
        var start = menu(layout);
        return start.reduce(function (p, b) {
          return p.then(function () { return b.method === 'skip' ? gd : Plotly[b.method].apply(Plotly, [gd].concat(clone(b.args))); });
        }, plot(data)).then(function () { return typeof gd === 'string' ? document.getElementById(gd) : gd; });
      }
    } catch (e) { console.error('country view failed', e); }
    return plot(data);
  };
})();
