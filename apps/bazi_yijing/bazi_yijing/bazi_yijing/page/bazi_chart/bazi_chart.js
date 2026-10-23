// Copyright (c) 2026, Yippine
// bazi-chart：八字排盤。演算法恆在後端 engine（SESE 單一真相源），本層僅渲染。
frappe.pages['bazi-chart'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('八字排盤'),
		single_column: true,
	});
	page.$body = $(page.body);

	let state = {
		chart: null,          // 最近一次排盤 payload
		isLoading: false,     // 防重複請求
		epistemicLevel: '全顯示',
	};

	const API = 'bazi_yijing.bazi_yijing.page.bazi_chart.';
	const TIER_HINT = {
		T1: 'T1 純數學（可獨立驗證）',
		T2: 'T2 觀察近似（節氣/均時差）',
		T3: 'T3 系統建構（詮釋層，結構真∧預測偽）',
	};
	const TIER_CHIP_TEXT = {
		T1: __('數學事實'),
		T2: __('曆法近似'),
		T3: __('傳統詮釋'),
	};

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_defaults(state).then(() => _render_form_defaults(state));
	}

	// --- 資料層 ---
	function _load_defaults(state) {
		return frappe.call({ method: API + 'bazi_chart.get_defaults' }).then((r) => {
			if (r.message) {
				state.trueSolarDefault = r.message.true_solar_default;
				state.epistemicLevel = r.message.epistemic_label_level || '全顯示';
			}
		});
	}

	function _load_chart(state, save) {
		const values = _collect_inputs(page);
		if (!values) return Promise.resolve(null);
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		return frappe
			.call({
				method: API + '_chart_api.' + (save ? 'create_chart' : 'preview_chart'),
				args: values,
			})
			.then((r) => {
				state.chart = r.message;
				return r.message;
			})
			.finally(() => {
				state.isLoading = false;
			});
	}

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;max-width:1080px">
				<div class="by-input-card frappe-card" style="padding:16px;margin-bottom:16px">
					<div class="row">
						<div class="col-sm-3"><label>${__('姓名')}</label><input class="form-control" data-field="person_name" placeholder="${__('（選填）')}"></div>
						<div class="col-sm-2"><label>${__('性別')}</label><select class="form-control" data-field="sex"><option>男</option><option>女</option></select></div>
						<div class="col-sm-3"><label>${__('公曆生辰')}</label><input class="form-control" type="datetime-local" data-field="birth_datetime"></div>
						<div class="col-sm-2"><label>${__('時區(+h)')}</label><input class="form-control" type="number" step="0.5" value="8" data-field="tz_offset"></div>
						<div class="col-sm-2"><label>${__('經度(東正)')}</label><input class="form-control" type="number" step="0.1" placeholder="121.5" data-field="longitude"></div>
					</div>
					<div style="margin-top:10px;display:flex;gap:12px;align-items:center">
						<label style="margin:0"><input type="checkbox" data-field="true_solar"> ${__('真太陽時修正')} <span class="by-tier-chip" data-tier="T2">${TIER_CHIP_TEXT.T2}</span></label>
						<button class="btn btn-primary btn-sm by-btn-preview">${__('排盤（預覽）')}</button>
						<button class="btn btn-default btn-sm by-btn-save">${__('排盤並儲存')}</button>
						<span class="by-saved-name text-muted"></span>
					</div>
				</div>
				<div class="by-chart-result"></div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-tier-chip{font-size:10px;border-radius:8px;padding:1px 6px;background:var(--bg-light-gray,#f3f3f3);border:1px solid var(--border-color,#ddd);cursor:help}
				.by-pillar-table td,.by-pillar-table th{text-align:center;padding:6px 10px}
				.by-god-tag{display:inline-block;font-size:11px;background:var(--bg-purple,#f0e7ff);border-radius:8px;padding:0 6px;margin:1px}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-wuxing-bar{height:14px;border-radius:4px;display:inline-block;vertical-align:middle}
			</style>
		`);
	}

	function _render_form_defaults(state) {
		if (state.trueSolarDefault) {
			page.$body.find('[data-field="true_solar"]').prop('checked', true);
		}
	}

	function _render_chart(state) {
		const c = state.chart;
		if (!c) return;
		const $out = page.$body.find('.by-chart-result');
		const order = ['year', 'month', 'day', 'hour'];
		const zh = { year: '年柱', month: '月柱', day: '日柱', hour: '時柱' };
		const showTier = state.epistemicLevel !== '隱藏';

		const godRows = order
			.map((p) => {
				const gz = c.pillars[p];
				const branchKey = zh[p][0] + '支' + gz[1];
				const hidden = (c.hidden_stems[branchKey] || [])
					.map((hs) => {
						const g = c.ten_gods[zh[p][0] + '支' + gz[1] + '藏' + hs];
						return `${hs}${g ? `<span class="by-god-tag">${g}</span>` : ''}`;
					})
					.join(' ');
				const stemGod = p === 'day' ? __('日主') : c.ten_gods[zh[p][0] + '干' + gz[0]] || '';
				return `<tr><th>${__(zh[p])}</th>
					<td style="font-size:20px">${gz[0]}<div><span class="by-god-tag">${stemGod}</span></div></td>
					<td style="font-size:20px">${gz[1]}<div class="by-derivation">${__('藏干')}：${hidden}</div></td></tr>`;
			})
			.join('');

		const maxCount = Math.max(...Object.values(c.wuxing_distribution), 1);
		const WUXING_COLOR = { 木: '#48bb78', 火: '#f56565', 土: '#b7791f', 金: '#a0aec0', 水: '#4299e1' };
		const wuxingRows = Object.entries(c.wuxing_distribution)
			.map(
				([w, n]) =>
					`<div>${w} <span class="by-wuxing-bar" style="width:${(n / maxCount) * 160}px;background:${WUXING_COLOR[w]}"></span> ${n}</div>`
			)
			.join('');

		const luckCells = c.luck_cycles
			.map(
				(lc) => `<td>
					<div class="by-derivation">${lc.start_age}${__('歲')}</div>
					<div style="font-size:16px">${lc.pillar}</div>
					<details class="by-derivation"><summary>${__('推導')}</summary>${(lc.derivation || []).join('<br>')}</details>
				</td>`
			)
			.join('');

		$out.html(`
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('四柱')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span><span class="by-tier-chip" data-tier="T3">${__('十神')}=${TIER_CHIP_TEXT.T3}</span>` : ''}</h5>
				<table class="table by-pillar-table"><tbody>${godRows}</tbody></table>
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('五行分布')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span>` : ''}</h5>${wuxingRows}
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('大運')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span>` : ''}</h5>
				<table class="table by-pillar-table"><tr>${luckCells}</tr></table>
			</div>
			<div class="frappe-card" style="padding:16px">
				<h5>${__('這是怎麼算出來的')}</h5>
				<div class="by-derivation">${frappe.utils.escape_html(c.derivation_chain.epistemic_note || '')}</div>
				<details open><summary>${__('四柱推導')}</summary><div class="by-derivation">${(c.derivation_chain.four_pillars || []).map(frappe.utils.escape_html).join('<br>')}</div></details>
				<details><summary>${__('十神機制（skip-k 引用）')}</summary><div class="by-derivation">${(c.derivation_chain.ten_gods || []).map(frappe.utils.escape_html).join('<br>')}</details>
			</div>
		`);
	}

	// --- 事件層 ---
	function _bind_events(page, state) {
		page.$body.on('click', '.by-btn-preview', () =>
			_load_chart(state, false).then((m) => m && _render_chart(state))
		);
		page.$body.on('click', '.by-btn-save', () =>
			_load_chart(state, true).then((m) => {
				if (!m) return;
				_render_chart(state);
				page.$body.find('.by-saved-name').text(__('已儲存：') + m.name);
			})
		);
		page.$body.on('mouseenter', '.by-tier-chip', function () {
			this.title = TIER_HINT[$(this).data('tier')] || '';
		});
	}

	// --- 協調層工具（讀表單，無業務邏輯） ---
	function _collect_inputs(page) {
		const get = (f) => page.$body.find(`[data-field="${f}"]`);
		const birth = get('birth_datetime').val();
		if (!birth) {
			frappe.msgprint(__('請輸入公曆生辰'));
			return null;
		}
		const trueSolar = get('true_solar').is(':checked');
		const longitude = get('longitude').val();
		if (trueSolar && !longitude) {
			frappe.msgprint(__('真太陽時修正需提供經度（東經為正）'));
			return null;
		}
		return {
			person_name: get('person_name').val() || __('未命名'),
			sex: get('sex').val(),
			birth_datetime: birth.replace('T', ' '),
			tz_offset: get('tz_offset').val() || 8,
			true_solar: trueSolar ? 1 : 0,
			longitude: longitude || null,
		};
	}

	_init_page(state);
};
