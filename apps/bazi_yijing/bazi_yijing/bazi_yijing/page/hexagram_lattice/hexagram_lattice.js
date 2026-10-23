// Copyright (c) 2026, Yippine
// hexagram-lattice：64 卦 bit-lattice 導航。結構資料由後端 engine 供給，本層僅渲染。
frappe.pages['hexagram-lattice'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('六十四卦導航'),
		single_column: true,
	});
	page.$body = $(page.body);

	let state = {
		lattice: null,     // 8×8 網格資料
		selected: null,    // 當前選中卦 n（0–63）
		isLoading: false,
	};

	const API = 'bazi_yijing.bazi_yijing.page.hexagram_lattice._lattice_api.';

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_lattice(state).then(() => _render_grid(state));
	}

	// --- 資料層 ---
	function _load_lattice(state) {
		return frappe.call({ method: API + 'get_lattice' }).then((r) => {
			state.lattice = r.message.rows;
		});
	}

	function _load_detail(state, n) {
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		return frappe
			.call({ method: API + 'get_detail', args: { n: n } })
			.then((r) => r.message)
			.finally(() => (state.isLoading = false));
	}

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;display:flex;gap:16px;flex-wrap:wrap">
				<div class="by-grid-area" style="overflow-x:auto"></div>
				<div class="by-detail-area frappe-card" style="padding:16px;min-width:300px;flex:1">
					<div class="text-muted">${__('點選任一卦查看 6-bit 分解與錯綜互導航')}</div>
				</div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-hex-cell{width:56px;height:56px;text-align:center;cursor:pointer;border:1px solid var(--border-color,#e2e2e2);vertical-align:middle}
				.by-hex-cell:hover{background:var(--bg-light-gray,#f5f0ff)}
				.by-hex-cell.selected{outline:2px solid var(--primary,#7c3aed)}
				.by-hex-cell svg{display:block;margin:2px auto 0}
				.by-jump{cursor:pointer;color:var(--primary,#7c3aed)}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-hex-figure{display:inline-block;text-align:center}
				.by-hex-figure svg{display:block;margin:0 auto}
				.by-hex-figure .by-hex-name{font-size:16px;font-weight:600;margin-top:6px}
			</style>
		`);
	}

	// renderHexLines(hexInt, {movingMask, size}) → SVG 字串。bit0（初爻）在最下；
	// 陽爻=實線一條、陰爻=中斷兩段；動爻（movingMask 對應 bit）用 accent 色 #4263EB 加粗 + 右側小圓點；一般爻用 currentColor。
	function renderHexLines(hexInt, opts) {
		opts = opts || {};
		const movingMask = opts.movingMask || 0;
		const size = opts.size || 60;
		const accent = '#4263EB';
		const w = size;
		const lineH = Math.max(3, Math.round(size * 0.11));
		const gap = Math.max(2, Math.round(size * 0.07));
		const h = 6 * lineH + 5 * gap;
		let rows = '';
		for (let pos = 0; pos < 6; pos++) {
			const yang = (hexInt >> pos) & 1;
			const moving = (movingMask >> pos) & 1;
			const y = h - (pos + 1) * lineH - pos * gap;
			const stroke = moving ? accent : 'currentColor';
			const strokeW = moving ? Math.max(2, lineH) : lineH;
			let seg;
			if (yang) {
				seg = `<rect x="0" y="${y}" width="${w}" height="${strokeW}" fill="${stroke}"/>`;
			} else {
				const segW = w * 0.42;
				seg = `<rect x="0" y="${y}" width="${segW}" height="${strokeW}" fill="${stroke}"/>` +
					`<rect x="${w - segW}" y="${y}" width="${segW}" height="${strokeW}" fill="${stroke}"/>`;
			}
			const dot = moving ? `<circle cx="${w + 6}" cy="${y + strokeW / 2}" r="${Math.max(2, lineH / 2)}" fill="${accent}"/>` : '';
			rows += seg + dot;
		}
		return `<svg width="${w + 14}" height="${h}" viewBox="0 0 ${w + 14} ${h}" xmlns="http://www.w3.org/2000/svg">${rows}</svg>`;
	}

	function _render_grid(state) {
		const head =
			'<tr><th></th>' +
			state.lattice[0].map((c) => `<th style="text-align:center">${c.lower.symbol}<br>${c.lower.name}</th>`).join('') +
			'</tr>';
		const rows = state.lattice
			.map(
				(row) =>
					`<tr><th style="text-align:center">${row[0].upper.symbol}<br>${row[0].upper.name}</th>` +
					row
						.map(
							(c) => `<td class="by-hex-cell${c.n === state.selected ? ' selected' : ''}" data-n="${c.n}" title="${frappe.utils.escape_html(c.name)}">
								${renderHexLines(c.n, { size: 32 })}</td>`
						)
						.join('') +
					'</tr>'
			)
			.join('');
		page.$body.find('.by-grid-area').html(
			`<table style="border-collapse:collapse">${head}${rows}</table>
			<div class="by-derivation" style="margin-top:6px">${__('列=上卦、欄=下卦（先天序）；64=2⁶ MECE 完備')}</div>`
		);
	}

	function _render_detail(detail, state) {
		if (!detail) return;
		const lines = detail.lines
			.slice()
			.reverse()
			.map(
				(l) => `<tr><td>${__('第') + l.position + __('爻')}</td><td>${l.yang ? '⚊ ' + __('陽') : '⚋ ' + __('陰')}</td>
					<td>${l.central ? __('得中（二五）') : ''}</td><td>${l.correct ? __('當位') : __('不當位')}</td></tr>`
			)
			.join('');
		const neighbors = detail.neighbors
			.map((nb) => `<li>${__('第') + nb.line + __('爻變')} → <span class="by-jump" data-n="${nb.n}">${nb.name}(${nb.n})</span></li>`)
			.join('');
		const rel = (label, r, mech) =>
			`<li>${label}：<span class="by-jump" data-n="${r.n}">${r.name}(${r.n})</span> <span class="by-derivation">${mech}</span></li>`;

		page.$body.find('.by-detail-area').html(`
			<div class="by-hex-figure">${renderHexLines(detail.n, { size: 70 })}<div class="by-hex-name">${detail.name}</div></div>
			<div class="by-derivation" style="margin-top:8px">${__('上卦')} ${detail.upper.name}（${detail.upper.nature}，${__('先天')}${detail.upper.xiantian}）／
				${__('下卦')} ${detail.lower.name}（${detail.lower.nature}，${__('先天')}${detail.lower.xiantian}）／
				${__('三才')} ${__('天')}${detail.sancai['天']} ${__('人')}${detail.sancai['人']} ${__('地')}${detail.sancai['地']}</div>
			<table class="table table-sm" style="margin-top:8px">${lines}</table>
			<h6>${__('結構變換')}</h6>
			<ul>
				${rel(__('錯卦'), detail.inverse, __('鏡像視角'))}
				${rel(__('綜卦'), detail.reverse, __('倒過來看'))}
				${rel(__('互卦'), detail.mutual, __('內部另一層結構'))}
				${rel(__('全爻變'), detail.all_moving, __('六爻皆動'))}
			</ul>
			<h6>${__('一爻變鄰居')}</h6>
			<ul>${neighbors}</ul>
			<details class="by-derivation"><summary>${__('研究細節')}</summary>
				<div>n=${detail.n}・0b${detail.bits}</div>
				<div>${rel(__('錯卦'), detail.inverse, 'NOT')}</div>
				<div>${rel(__('綜卦'), detail.reverse, 'bit reversal')}</div>
				<div>${rel(__('互卦'), detail.mutual, 'bits 1-3 | 2-4')}</div>
				<div>${rel(__('全爻變'), detail.all_moving, 'XOR 0b111111')}</div>
				<div>${frappe.utils.escape_html(detail.epistemic_note)}</div>
			</details>
		`);
	}

	// --- 事件層 ---
	function _bind_events(page, state) {
		page.$body.on('click', '.by-hex-cell, .by-jump', function () {
			state.selected = parseInt($(this).data('n'), 10);
			_load_detail(state, state.selected).then((d) => {
				_render_grid(state);
				_render_detail(d, state);
			});
		});
	}

	_init_page(state);
};
