// Copyright (c) 2026, Yippine
// by-glossary：命理字典。分類篩選 + 搜尋 + 卡片網格；卦名類渲染小爻線圖；點卡展開 detail。
frappe.pages['by-glossary'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('命理字典'),
		single_column: true,
	});
	page.$body = $(page.body);

	const API = 'bazi_yijing.bazi_yijing.page.by_glossary._glossary_api.';

	let state = {
		categories: [],
		activeCategory: '',
		keyword: '',
		cards: [],
		expanded: null,
		isLoading: false,
	};

	// renderHexLines(hexInt, {movingMask, size}) → SVG 字串（複製自 hexagram_lattice.js 爻線 helper）。
	// bit0（初爻）在最下；陽爻=實線一條、陰爻=中斷兩段；一般爻用 currentColor。
	function renderHexLines(hexInt, opts) {
		opts = opts || {};
		const size = opts.size || 40;
		const w = size;
		const lineH = Math.max(3, Math.round(size * 0.11));
		const gap = Math.max(2, Math.round(size * 0.07));
		const h = 6 * lineH + 5 * gap;
		let rows = '';
		for (let pos = 0; pos < 6; pos++) {
			const yang = (hexInt >> pos) & 1;
			const y = h - (pos + 1) * lineH - pos * gap;
			let seg;
			if (yang) {
				seg = `<rect x="0" y="${y}" width="${w}" height="${lineH}" fill="currentColor"/>`;
			} else {
				const segW = w * 0.42;
				seg = `<rect x="0" y="${y}" width="${segW}" height="${lineH}" fill="currentColor"/>` +
					`<rect x="${w - segW}" y="${y}" width="${segW}" height="${lineH}" fill="currentColor"/>`;
			}
			rows += seg;
		}
		return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg">${rows}</svg>`;
	}

	function _inject_styles() {
		if (window.bazi_yijing && window.bazi_yijing.injectPageStyles) {
			window.bazi_yijing.injectPageStyles('by-glossary-style', `
				.by-glossary-chip{display:inline-block;padding:4px 12px;margin:0 6px 6px 0;border-radius:14px;
					border:1px solid var(--border-color,#e2e2e2);cursor:pointer;font-size:12px}
				.by-glossary-chip.active{background:var(--primary,#4263EB);color:#fff;border-color:var(--primary,#4263EB)}
				.by-glossary-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px;margin-top:12px}
				.by-glossary-card{padding:12px;cursor:pointer;transition:box-shadow .15s}
				.by-glossary-card:hover{box-shadow:0 2px 8px rgba(0,0,0,.08)}
				.by-glossary-term{font-size:18px;font-weight:600}
				.by-glossary-oneliner{font-size:12px;color:var(--text-muted,#6c757d);margin-top:4px}
				.by-glossary-hexfig{margin-bottom:6px}
				.by-glossary-detail{font-size:12px;color:var(--text-muted,#6c757d);margin-top:8px;
					border-top:1px dashed var(--border-color,#e2e2e2);padding-top:8px;white-space:pre-wrap}
			`);
		}
	}

	function _init_page(state) {
		_inject_styles();
		_render_shell(page, state);
		_bind_events(page, state);
		_load_categories(state).then(() => {
			_render_chips(state);
			return _load_cards(state).then(() => _render_grid(state));
		});
	}

	// --- 資料層 ---
	function _load_categories(state) {
		return frappe.call({ method: API + 'get_categories' }).then((r) => {
			state.categories = (r.message && r.message.categories) || [];
		});
	}

	function _load_cards(state) {
		if (state.isLoading) return Promise.resolve();
		state.isLoading = true;
		return frappe
			.call({
				method: API + 'list_cards',
				args: { category: state.activeCategory || undefined, keyword: state.keyword || undefined },
			})
			.then((r) => {
				state.cards = (r.message && r.message.cards) || [];
			})
			.always(() => (state.isLoading = false));
	}

	function _load_detail(term) {
		return frappe.call({ method: API + 'get_detail', args: { term: term } }).then((r) => r.message);
	}

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px">
				<div class="by-glossary-search" style="margin-bottom:8px">
					<input type="text" class="form-control by-glossary-search-input" placeholder="${__('搜尋詞條…')}" style="max-width:280px;display:inline-block" />
				</div>
				<div class="by-glossary-chips"></div>
				<div class="by-glossary-grid"></div>
			</div>
		`);
		_render_chips(state);
	}

	function _render_chips(state) {
		const all = `<span class="by-glossary-chip${!state.activeCategory ? ' active' : ''}" data-category="">${__('全部')}</span>`;
		const chips = state.categories
			.map((c) => `<span class="by-glossary-chip${c === state.activeCategory ? ' active' : ''}" data-category="${c}">${__(c)}</span>`)
			.join('');
		page.$body.find('.by-glossary-chips').html(all + chips);
	}

	function _render_grid(state) {
		if (!state.cards.length) {
			page.$body.find('.by-glossary-grid').html(`<div class="text-muted">${__('查無詞條')}</div>`);
			return;
		}
		const html = state.cards
			.map((c) => {
				const isHex = c.category === '卦名' && c.icon_hint !== '' && c.icon_hint !== null && !isNaN(parseInt(c.icon_hint, 10));
				const hexFig = isHex ? `<div class="by-glossary-hexfig">${renderHexLines(parseInt(c.icon_hint, 10), { size: 36 })}</div>` : '';
				const isExpanded = state.expanded === c.term;
				return `
					<div class="frappe-card by-glossary-card" data-term="${frappe.utils.escape_html(c.term)}">
						${hexFig}
						<div class="by-glossary-term">${frappe.utils.escape_html(c.term)}</div>
						<div class="by-glossary-oneliner">${frappe.utils.escape_html(c.one_liner || '')}</div>
						<div class="by-glossary-detail-slot">${isExpanded ? '<div class="text-muted">' + __('載入中…') + '</div>' : ''}</div>
					</div>
				`;
			})
			.join('');
		page.$body.find('.by-glossary-grid').html(html);
		if (state.expanded) {
			_load_detail(state.expanded).then((d) => {
				if (!d) return;
				page.$body
					.find(`.by-glossary-card[data-term="${frappe.utils.escape_html(state.expanded)}"] .by-glossary-detail-slot`)
					.html(`<div class="by-glossary-detail">${frappe.utils.escape_html(d.detail || '')}</div>`);
			});
		}
	}

	// --- 事件層 ---
	function _bind_events(page, state) {
		page.$body.on('click', '.by-glossary-chip', function () {
			state.activeCategory = $(this).data('category') || '';
			_render_chips(state);
			_load_cards(state).then(() => _render_grid(state));
		});

		let searchTimer = null;
		page.$body.on('input', '.by-glossary-search-input', function () {
			const val = $(this).val();
			clearTimeout(searchTimer);
			searchTimer = setTimeout(() => {
				state.keyword = val;
				_load_cards(state).then(() => _render_grid(state));
			}, 300);
		});

		page.$body.on('click', '.by-glossary-card', function () {
			const term = $(this).data('term');
			state.expanded = state.expanded === term ? null : term;
			_render_grid(state);
		});
	}

	_init_page(state);
};
