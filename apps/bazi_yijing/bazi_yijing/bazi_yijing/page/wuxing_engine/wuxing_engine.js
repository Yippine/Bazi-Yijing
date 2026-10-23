// Copyright (c) 2026, Yippine
// wuxing-engine：C_N(k) 循環圖 SVG 視覺化。拆環計算恆在後端 engine（SESE 單一真相源），本層僅繪圖。
frappe.pages['wuxing-engine'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('生剋引擎視覺化'),
		single_column: true,
	});

	let state = {
		n: 5,             // 節點數（2–12）
		k: 0,             // skip-k
		graph: null,      // 後端 C_N(k) 資料
		overlay: null,    // N=5 預設疊加 skip-1 剋環資料
		isLoading: false,
	};

	const API = 'bazi_yijing.bazi_yijing.page.wuxing_engine._cycle_api.get_graph';
	const CYCLE_COLORS = ['#7c3aed', '#e53e3e', '#38a169', '#dd6b20', '#3182ce', '#d53f8c'];

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_graph(state).then(() => _render_graph(state));
	}

	// --- 資料層 ---
	function _load_graph(state) {
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		const calls = [frappe.call({ method: API, args: { n: state.n, k: state.k } })];
		// N=5 且看 skip-0 時，疊加 skip-1（生環 + 剋星同圖 = 五行雙機制）
		const withOverlay = state.n === 5 && state.k === 0;
		if (withOverlay) calls.push(frappe.call({ method: API, args: { n: 5, k: 1 } }));
		return Promise.all(calls)
			.then((rs) => {
				state.graph = rs[0].message;
				state.overlay = withOverlay ? rs[1].message : null;
			})
			.finally(() => (state.isLoading = false));
	}

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;display:flex;gap:16px;flex-wrap:wrap">
				<div class="frappe-card" style="padding:16px">
					<div style="display:flex;gap:10px;align-items:center;margin-bottom:8px">
						<label style="margin:0">N</label>
						<input type="number" min="2" max="12" value="5" data-field="n" class="form-control" style="width:70px">
						<label style="margin:0">skip-k</label>
						<select data-field="k" class="form-control" style="width:90px"></select>
						<button class="btn btn-primary btn-sm by-btn-draw">${__('繪製')}</button>
					</div>
					<svg class="by-cycle-svg" width="420" height="420" viewBox="0 0 420 420"></svg>
				</div>
				<div class="frappe-card by-info-area" style="padding:16px;min-width:300px;flex:1"></div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-node{fill:var(--card-bg,#fff);stroke:#555;stroke-width:1.5}
				.by-node-label{font-size:16px;text-anchor:middle;dominant-baseline:central}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-prime-badge{display:inline-block;border-radius:10px;padding:2px 10px;font-size:12px;color:#fff}
			</style>
		`);
		_render_k_options(state);
	}

	function _render_k_options(state) {
		const $k = page.$body.find('[data-field="k"]');
		$k.empty();
		for (let k = 0; k <= state.n - 2; k++) {
			$k.append(`<option value="${k}">skip-${k}</option>`);
		}
		$k.val(Math.min(state.k, state.n - 2));
	}

	function _node_xy(i, n) {
		const angle = -Math.PI / 2 + (2 * Math.PI * i) / n;
		return { x: 210 + 165 * Math.cos(angle), y: 210 + 165 * Math.sin(angle) };
	}

	function _edges_svg(graph, colorByCycle, dashed) {
		const cycleOf = {};
		graph.cycles.forEach((cyc, ci) => cyc.forEach((node) => (cycleOf[node] = ci)));
		return graph.edges
			.map((e) => {
				const p1 = _node_xy(e.a, graph.n);
				const p2 = _node_xy(e.b, graph.n);
				// 縮短線段避免蓋住節點圓
				const dx = p2.x - p1.x, dy = p2.y - p1.y, len = Math.hypot(dx, dy);
				const ux = dx / len, uy = dy / len;
				const x1 = p1.x + ux * 24, y1 = p1.y + uy * 24;
				const x2 = p2.x - ux * 28, y2 = p2.y - uy * 28;
				const color = dashed ? '#e53e3e' : CYCLE_COLORS[colorByCycle ? cycleOf[e.a] % CYCLE_COLORS.length : 0];
				return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}"
					stroke-width="2" ${dashed ? 'stroke-dasharray="6 4"' : ''} marker-end="url(#by-arrow)">
					<title>${frappe.utils.escape_html(e.citation)}</title></line>`;
			})
			.join('');
	}

	function _render_graph(state) {
		const g = state.graph;
		if (!g) return;
		const nodes = g.labels
			.map((lb, i) => {
				const p = _node_xy(i, g.n);
				return `<circle class="by-node" cx="${p.x}" cy="${p.y}" r="22"></circle>
					<text class="by-node-label" x="${p.x}" y="${p.y}">${lb}</text>`;
			})
			.join('');
		page.$body.find('.by-cycle-svg').html(`
			<defs><marker id="by-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
				<path d="M0,0 L8,4 L0,8 z" fill="context-stroke"></path></marker></defs>
			${_edges_svg(g, true, false)}
			${state.overlay ? _edges_svg(state.overlay, false, true) : ''}
			${nodes}
		`);

		const cyclesText = g.cycles
			.map((cyc, ci) => `<li style="color:${CYCLE_COLORS[ci % CYCLE_COLORS.length]}">${cyc.map((i) => g.labels[i]).join(' → ')} →…</li>`)
			.join('');
		const badge = g.is_prime
			? `<span class="by-prime-badge" style="background:#38a169">${__('N 為質數：所有 skip-k 單一哈密頓圈')}</span>`
			: `<span class="by-prime-badge" style="background:#a0aec0">${__('N 非質數：存在拆環的 k')}</span>`;
		page.$body.find('.by-info-area').html(`
			<h5>C<sub>${g.n}</sub>(skip-${g.k})</h5>
			<div>${badge}</div>
			<div style="margin-top:8px">${frappe.utils.escape_html(g.note)}</div>
			${state.overlay ? `<div class="by-derivation" style="margin-top:4px">${__('虛線紅=skip-1 剋（五角星）；實線=skip-0 生（外環）——五行雙機制 M₁⊥M₂')}</div>` : ''}
			<div style="margin-top:8px">${__('獨立機制數')} ⌊N/2⌋ = <b>${g.mechanisms}</b></div>
			<ul style="margin-top:8px">${cyclesText}</ul>
			<hr>
			<div class="by-derivation">${frappe.utils.escape_html(g.epistemic_note)}</div>
			<div class="by-derivation" style="margin-top:6px">${__('懸停邊線可見機制引用（如「木(0)生火(1)（C_5(1) skip-0）」）')}</div>
		`);
	}

	// --- 事件層 ---
	function _bind_events(page, state) {
		page.$body.on('change', '[data-field="n"]', function () {
			state.n = Math.min(12, Math.max(2, parseInt($(this).val(), 10) || 5));
			$(this).val(state.n);
			state.k = 0;
			_render_k_options(state);
		});
		page.$body.on('click', '.by-btn-draw', () => {
			state.k = parseInt(page.$body.find('[data-field="k"]').val(), 10) || 0;
			_load_graph(state).then(() => _render_graph(state));
		});
	}

	_init_page(state);
};
