// Copyright (c) 2026, Yippine
// yijing-cast：易經起卦。卦變結構由後端 engine 計算（SESE 單一真相源），本層僅渲染爻線與引導。
frappe.pages['yijing-cast'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('易經起卦'),
		single_column: true,
	});
	page.$body = $(page.body);

	let state = {
		result: null,        // 最近一次起卦 payload
		isLoading: false,
		defaultMethod: '金錢',
		epistemicLevel: '全顯示',
	};

	const API = 'bazi_yijing.bazi_yijing.page.yijing_cast.';

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_defaults(state).then(() => _render_method_default(state));
	}

	// --- 資料層 ---
	function _load_defaults(state) {
		return frappe.call({ method: API + 'yijing_cast.get_defaults' }).then((r) => {
			if (r.message) {
				state.defaultMethod = r.message.default_cast_method || '金錢';
				state.epistemicLevel = r.message.epistemic_label_level || '全顯示';
			}
		});
	}

	function _load_cast(state) {
		const question = page.$body.find('[data-field="question"]').val();
		if (!question) {
			frappe.msgprint(__('請先寫下你要反思的問題'));
			return Promise.resolve(null);
		}
		const method = page.$body.find('[data-field="cast_method"]').val();
		const castInput = page.$body.find('[data-field="cast_input"]').val();
		if (method === '數字' && !castInput) {
			frappe.msgprint(__('數字起卦請輸入 n1,n2[,n3]'));
			return Promise.resolve(null);
		}
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		return frappe
			.call({
				method: API + '_cast_api.cast',
				args: { question: question, cast_method: method, cast_input: castInput },
			})
			.then((r) => {
				state.result = r.message;
				return r.message;
			})
			.always(() => {
				state.isLoading = false;
			});
	}

	function _load_save_reflection(state) {
		const text = page.$body.find('[data-field="reflection"]').val();
		if (!state.result || !text) return Promise.resolve(null);
		return frappe.call({
			method: API + '_cast_api.save_reflection',
			args: { name: state.result.name, reflection: text },
		});
	}

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;max-width:1080px">
				<div class="frappe-card" style="padding:16px;margin-bottom:16px">
					<label>${__('問題（結構化反思的對象，非預測目標）')}</label>
					<textarea class="form-control" rows="2" data-field="question"></textarea>
					<div class="row" style="margin-top:10px">
						<div class="col-sm-3"><label>${__('起卦法')}</label>
							<select class="form-control" data-field="cast_method">
								<option>金錢</option><option>蓍草</option><option>數字</option>
							</select></div>
						<div class="col-sm-4 by-num-input" style="display:none"><label>${__('數字 n1,n2[,n3]')}</label>
							<input class="form-control" data-field="cast_input" placeholder="17,32,9"></div>
						<div class="col-sm-3" style="display:flex;align-items:flex-end">
							<button class="btn btn-primary btn-sm by-btn-cast">${__('起卦')}</button></div>
					</div>
				</div>
				<div class="by-cast-result"></div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-hex-figure{display:inline-block;margin:0 14px;text-align:center;vertical-align:middle}
				.by-hex-figure svg{display:block;margin:0 auto}
				.by-hex-figure .by-hex-name{font-size:20px;font-weight:600;margin-top:6px}
				.by-hex-figure.by-hex-figure-sm .by-hex-name{font-size:13px;font-weight:600;margin-top:4px}
				.by-term{cursor:pointer;border-bottom:1px dotted var(--text-muted,#6c757d)}
				.by-hex-arrow{display:inline-block;vertical-align:middle;font-size:26px;margin:0 10px;color:var(--text-muted,#999)}
				.by-hex-row{display:flex;align-items:center;flex-wrap:wrap;justify-content:center;padding:10px 0}
				.by-struct-row{display:flex;gap:20px;flex-wrap:wrap;justify-content:flex-start}
				.by-struct-item{text-align:center;max-width:150px}
				.by-struct-item p{font-size:12px;color:var(--text-muted,#6c757d);margin:6px 0 0}
				.by-tier-chip{font-size:10px;border-radius:8px;padding:1px 6px;background:var(--bg-light-gray,#f3f3f3);border:1px solid var(--border-color,#ddd)}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-prompt{border-left:3px solid var(--primary,#7c3aed);padding:6px 10px;margin:8px 0;background:var(--bg-light-gray,#fafafa)}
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

	function _render_method_default(state) {
		page.$body.find('[data-field="cast_method"]').val(state.defaultMethod).trigger('change');
	}

	function _hex_figure(info, movingMask, label, size) {
		const svg = renderHexLines(info.n, { movingMask: movingMask || 0, size: size || 60 });
		const small = size && size < 50 ? ' by-hex-figure-sm' : '';
		return `<div class="by-hex-figure${small}" title="${frappe.utils.escape_html(info.name)}">
			${label ? `<div class="by-derivation">${label}</div>` : ''}
			${svg}
			<div class="by-hex-name by-term" data-term="${frappe.utils.escape_html(info.name)}">${info.name}</div>
		</div>`;
	}

	const STRUCT_NOTES = {
		mutual: __('事情內部的另一層結構'),
		inverse: __('完全相反的鏡像視角'),
		reverse: __('換個立場倒過來看'),
	};

	function _render_result(state) {
		const r = state.result;
		if (!r) return;
		const showTier = state.epistemicLevel !== '隱藏';
		const symbols = (r.symbols || [])
			.map(
				(s) => `<li>${frappe.utils.escape_html(s.mapping_key)}：${frappe.utils.escape_html(s.symbol_meaning)}
					${showTier ? `<span class="by-tier-chip">${s.epistemic_tier}</span><span class="by-tier-chip">${s.verdict || '未裁決'}</span>` : ''}
					<span class="by-derivation">C₁${s.context_c1 ? '✓' : '✗'} C₂${s.context_c2 ? '✓' : '✗'} C₃${s.context_c3 ? '✓' : '✗'}</span></li>`
			)
			.join('');
		const prompts = (r.reflection_prompts || [])
			.map((p) => `<div class="by-prompt">${frappe.utils.escape_html(p)}</div>`)
			.join('');

		const castChain =
			`<div class="by-hex-row">
				${_hex_figure(r.original, r.moving_mask, r.hamming ? __('本卦') : '', 90)}
				${r.hamming ? `<div class="by-hex-arrow">→</div>${_hex_figure(r.resulting, null, __('之卦'), 90)}` : ''}
			</div>`;

		const structRow =
			`<div class="by-struct-row">
				<div class="by-struct-item">${_hex_figure(r.mutual, null, __('互卦'), 40)}<p>${STRUCT_NOTES.mutual}</p></div>
				<div class="by-struct-item">${_hex_figure(r.inverse, null, __('錯卦'), 40)}<p>${STRUCT_NOTES.inverse}</p></div>
				<div class="by-struct-item">${_hex_figure(r.reverse, null, __('綜卦'), 40)}<p>${STRUCT_NOTES.reverse}</p></div>
			</div>`;

		page.$body.find('.by-cast-result').html(`
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5 style="text-align:center">${__('問題')}：${frappe.utils.escape_html(r.question)}</h5>
				${castChain}
				<div class="by-derivation" style="text-align:center">${__('變動爻數')}：${r.hamming}</div>
				<details class="by-derivation"><summary>${__('研究細節')}</summary>
					<div>${__('本卦')} n=${r.original.n}（0b${r.original.bits}）／${__('之卦')} n=${r.resulting.n}（0b${r.resulting.bits}）／moving_mask=0b${r.moving_mask.toString(2).padStart(6, '0')}</div>
					<details><summary>${__('起卦過程')}</summary>${(r.cast_derivation || []).map(frappe.utils.escape_html).join('<br>')}</details>
					<details><summary>${__('卦變推導（DerivationChain）')}</summary><pre>${frappe.utils.escape_html(JSON.stringify(r.derivation, null, 1))}</pre></details>
				</details>
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('結構卡：換個角度看同一件事')}</h5>
				${structRow}
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('象意（欠定映射，詮釋選擇在你）')} ${showTier ? '<span class="by-tier-chip">T3</span>' : ''}</h5>
				${symbols ? `<ul>${symbols}</ul>` : `<div class="by-derivation">${__('尚無象意資料（BY Symbol Mapping 待充實）')}</div>`}
			</div>
			<div class="frappe-card" style="padding:16px">
				<h5>${__('結構化反思引導（非吉凶斷言）')}</h5>${prompts}
				<label style="margin-top:8px">${__('你的反思記錄')}</label>
				<textarea class="form-control" rows="3" data-field="reflection"></textarea>
				<button class="btn btn-default btn-sm by-btn-reflect" style="margin-top:8px">${__('保存反思')}</button>
				<span class="by-reflect-saved text-muted"></span>
			</div>
		`);
	}

	// 行內字卡 tooltip（P2 接點）：查詢 BY Glossary Card，查無詞條則靜默不彈窗。
	function _show_glossary_tooltip(term) {
		frappe.call({
			method: 'bazi_yijing.bazi_yijing.page.by_glossary._glossary_api.get_term_card',
			args: { term: term },
		}).then((r) => {
			const c = r.message;
			if (!c) return;
			const detailSnippet = (c.detail || '').slice(0, 120);
			frappe.msgprint({
				title: c.term,
				message: `<div>${frappe.utils.escape_html(c.one_liner || '')}</div>
					${detailSnippet ? `<div class="text-muted" style="margin-top:8px">${frappe.utils.escape_html(detailSnippet)}</div>` : ''}
					<div style="margin-top:8px"><a href="/app/by-glossary" target="_blank">${__('在命理字典看更多')}</a></div>`,
			});
		});
	}

	// --- 事件層 ---
	function _bind_events(page, state) {
		page.$body.on('click', '.by-term', function (e) {
			e.stopPropagation();
			_show_glossary_tooltip($(this).data('term'));
		});
		page.$body.on('change', '[data-field="cast_method"]', function () {
			page.$body.find('.by-num-input').toggle($(this).val() === '數字');
		});
		page.$body.on('click', '.by-btn-cast', () =>
			_load_cast(state).then((m) => m && _render_result(state))
		);
		page.$body.on('click', '.by-btn-reflect', () =>
			_load_save_reflection(state).then(
				(r) => r && page.$body.find('.by-reflect-saved').text(__('已保存'))
			)
		);
	}

	_init_page(state);
};
