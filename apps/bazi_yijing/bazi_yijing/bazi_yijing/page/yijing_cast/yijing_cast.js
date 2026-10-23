// Copyright (c) 2026, Yippine
// yijing-cast：易經起卦。卦變結構由後端 engine 計算（SESE 單一真相源），本層僅渲染爻線與引導。
frappe.pages['yijing-cast'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('易經起卦'),
		single_column: true,
	});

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
			.finally(() => {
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
				.by-hex-figure{display:inline-block;margin:0 14px;text-align:center}
				.by-hex-line{width:72px;height:9px;margin:4px auto;display:flex;justify-content:space-between}
				.by-hex-line .seg{background:var(--text-color,#333);height:100%}
				.by-hex-line.moving .seg{background:#e53e3e}
				.by-tier-chip{font-size:10px;border-radius:8px;padding:1px 6px;background:var(--bg-light-gray,#f3f3f3);border:1px solid var(--border-color,#ddd)}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-prompt{border-left:3px solid var(--primary,#7c3aed);padding:6px 10px;margin:8px 0;background:var(--bg-light-gray,#fafafa)}
			</style>
		`);
	}

	function _render_method_default(state) {
		page.$body.find('[data-field="cast_method"]').val(state.defaultMethod).trigger('change');
	}

	function _hex_figure(info, movingMask, label) {
		// 爻線：position 1（bit 0）在最下；陽=整條、陰=兩段；動爻標紅
		let lines = '';
		for (let i = 5; i >= 0; i--) {
			const yang = (info.n >> i) & 1;
			const moving = movingMask !== null && (movingMask >> i) & 1;
			lines += `<div class="by-hex-line${moving ? ' moving' : ''}" title="${__('第') + (i + 1) + __('爻')}">
				${yang ? '<span class="seg" style="width:100%"></span>' : '<span class="seg" style="width:44%"></span><span class="seg" style="width:44%"></span>'}
			</div>`;
		}
		return `<div class="by-hex-figure">
			<div class="by-derivation">${label}</div>${lines}
			<div><b>${info.name}</b></div>
			<div class="by-derivation">${info.upper.symbol}${info.lower.symbol} ${info.upper.nature}${info.lower.nature}・0b${info.bits}</div>
		</div>`;
	}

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

		page.$body.find('.by-cast-result').html(`
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('卦象結構')} ${showTier ? '<span class="by-tier-chip">T1（6-bit 運算）</span>' : ''}
					<span class="by-derivation">${__('漢明距離')}：${r.hamming}・${r.name}</span></h5>
				<div style="overflow-x:auto;white-space:nowrap">
					${_hex_figure(r.original, r.moving_mask, __('本卦'))}
					${r.hamming ? _hex_figure(r.resulting, null, __('之卦')) : ''}
					${_hex_figure(r.mutual, null, __('互卦'))}
					${_hex_figure(r.inverse, null, __('錯卦'))}
					${_hex_figure(r.reverse, null, __('綜卦'))}
				</div>
				<details class="by-derivation"><summary>${__('起卦過程')}</summary>${(r.cast_derivation || []).map(frappe.utils.escape_html).join('<br>')}</details>
				<details class="by-derivation"><summary>${__('卦變推導（DerivationChain）')}</summary><pre>${frappe.utils.escape_html(JSON.stringify(r.derivation, null, 1))}</pre></details>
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

	// --- 事件層 ---
	function _bind_events(page, state) {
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
