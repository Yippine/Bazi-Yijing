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
		detailLevel: '研究',  // 簡明｜完整｜研究，映射自 BY Settings，可於結果頁頂部切換
		mode: 'wizard',       // wizard｜single，老手可切回單頁模式
		step: 1,              // 精靈目前步驟 1-3
		wizardValues: {},     // 精靈跨步驟暫存值
	};

	const API = 'bazi_yijing.bazi_yijing.page.bazi_chart.';
	const TIER_HINT = {
		T1: 'T1 數學事實（可獨立驗證）',
		T2: 'T2 曆法近似（節氣/均時差）',
		T3: 'T3 傳統詮釋（結構真∧非吉凶斷言）',
	};
	const TIER_CHIP_TEXT = {
		T1: __('數學事實'),
		T2: __('曆法近似'),
		T3: __('傳統詮釋'),
	};
	const EPISTEMIC_TO_DETAIL = {
		全顯示: '研究',
		僅T3: '完整',
		隱藏: '簡明',
	};
	const WUXING_COLOR = { 木: '#48bb78', 火: '#f56565', 土: '#b7791f', 金: '#a0aec0', 水: '#4299e1' };

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_defaults(state).then(() => {
			_render_form_defaults(state);
			const chartName = frappe.utils.get_url_arg('chart');
			if (chartName) {
				_load_chart_by_name(state, chartName).then((m) => m && _enter_detail_mode(state));
			} else {
				_render_wizard_step(state);
			}
		});
	}

	// --- 資料層 ---
	function _load_defaults(state) {
		return frappe.call({ method: API + 'bazi_chart.get_defaults' }).then((r) => {
			if (r.message) {
				state.trueSolarDefault = r.message.true_solar_default;
				state.epistemicLevel = r.message.epistemic_label_level || '全顯示';
				state.detailLevel = EPISTEMIC_TO_DETAIL[state.epistemicLevel] || '研究';
			}
		});
	}

	function _load_chart(state, save, values) {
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
			.always(() => {
				state.isLoading = false;
			});
	}

	function _load_chart_by_name(state, name) {
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		return frappe
			.call({ method: API + '_chart_api.get_chart', args: { name } })
			.then((r) => {
				state.chart = r.message;
				return r.message;
			})
			.always(() => {
				state.isLoading = false;
			});
	}

	// --- 渲染層：整體骨架 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;max-width:1080px">
				<div class="by-wizard-card frappe-card" style="padding:20px;margin-bottom:16px">
					<div class="by-wizard-dots" style="margin-bottom:14px;text-align:center"></div>
					<div class="by-wizard-steps"></div>
					<div style="margin-top:16px;display:flex;justify-content:space-between;align-items:center">
						<button class="btn btn-default btn-sm by-btn-prev">${__('上一步')}</button>
						<a href="#" class="by-btn-switch-single text-muted" style="font-size:12px">${__('進階：單頁模式')}</a>
						<button class="btn btn-primary btn-sm by-btn-next">${__('下一步')}</button>
					</div>
				</div>

				<div class="by-single-card frappe-card hidden" style="padding:16px;margin-bottom:16px">
					<div style="margin-bottom:8px;text-align:right">
						<a href="#" class="by-btn-switch-wizard text-muted" style="font-size:12px">${__('切回分步精靈')}</a>
					</div>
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

				<div class="by-detail-toggle hidden frappe-card" style="padding:10px 16px;margin-bottom:16px;display:flex;align-items:center;gap:10px">
					<span class="text-muted" style="font-size:12px">${__('詳細度')}</span>
					<div class="btn-group by-detail-btns">
						<button class="btn btn-xs btn-default" data-level="簡明">${__('簡明')}</button>
						<button class="btn btn-xs btn-default" data-level="完整">${__('完整')}</button>
						<button class="btn btn-xs btn-default" data-level="研究">${__('研究')}</button>
					</div>
				</div>
				<div class="by-chart-result"></div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-tier-chip{font-size:10px;border-radius:8px;padding:1px 6px;background:var(--bg-light-gray,#f3f3f3);border:1px solid var(--border-color,#ddd);cursor:help}
				.by-term{cursor:pointer;border-bottom:1px dotted var(--text-muted,#6c757d)}
				.by-pillar-table td,.by-pillar-table th{text-align:center;padding:6px 10px}
				.by-god-tag{display:inline-block;font-size:11px;background:var(--bg-purple,#f0e7ff);border-radius:8px;padding:0 6px;margin:1px}
				.by-derivation{font-size:12px;color:var(--text-muted,#6c757d)}
				.by-wuxing-bar{height:14px;border-radius:4px;display:inline-block;vertical-align:middle}
				.by-wizard-dots span{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--border-color,#ddd);margin:0 4px}
				.by-wizard-dots span.active{background:var(--by-accent,#4263EB)}
				.by-wizard-step h5{margin-bottom:4px}
				.by-step-hint{font-size:12px;color:var(--text-muted,#6c757d);margin-top:4px}
				.by-summary-card{border-radius:10px;padding:20px;margin-bottom:16px}
				.by-summary-card .by-headline{font-size:18px;font-weight:600;margin-bottom:6px}
				.by-summary-card .by-subline{font-size:12px;opacity:.85}
				.by-topic-card{margin-bottom:12px;padding:16px}
				.by-topic-card h5{margin-bottom:6px}
				.by-topic-card .by-topic-body{font-size:13px;line-height:1.7}
				.by-detail-btns .btn.active{background:var(--by-accent,#4263EB);color:#fff}
				.by-luck-timeline{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px}
				.by-luck-cell{flex:0 0 auto;min-width:110px;border:1px solid var(--border-color,#ddd);border-radius:8px;padding:8px 10px;text-align:center}
				.by-luck-cell.by-luck-current{border:2px solid var(--by-accent,#4263EB)}
			</style>
		`);
	}

	function _render_form_defaults(state) {
		if (state.trueSolarDefault) {
			page.$body.find('[data-field="true_solar"]').prop('checked', true);
		}
	}

	// --- 渲染層：Onboarding 分步精靈 ---
	const WIZARD_STEPS = [
		{
			key: 1,
			title: __('步驟一：出生年月日與時刻'),
			html: () => `
				<div class="by-wizard-step">
					<h5>${__('步驟一：出生年月日與時刻')}</h5>
					<label>${__('公曆生辰')}</label>
					<input class="form-control" type="datetime-local" data-field="birth_datetime">
					<div class="by-step-hint">${__('不確定出生時間？時辰不確定會影響「時柱」，可先用中午 12:00 概估，之後可再重新排盤。')}</div>
				</div>
			`,
		},
		{
			key: 2,
			title: __('步驟二：出生地與校正'),
			html: () => `
				<div class="by-wizard-step">
					<h5>${__('步驟二：出生地與校正')}</h5>
					<div class="row">
						<div class="col-sm-4"><label>${__('時區(+h)')}</label><input class="form-control" type="number" step="0.5" value="8" data-field="tz_offset"></div>
						<div class="col-sm-4"><label>${__('出生地經度（東經為正，選填）')}</label><input class="form-control" type="number" step="0.1" placeholder="121.5" data-field="longitude"></div>
					</div>
					<label style="margin-top:10px"><input type="checkbox" data-field="true_solar"> ${__('使用真太陽時修正')}</label>
					<div class="by-step-hint">${__('真太陽時＝依出生地經度校正「鐘表時間」與「太陽實際位置」的落差，排盤更精確；不確定經度可先不勾選。')}</div>
				</div>
			`,
		},
		{
			key: 3,
			title: __('步驟三：姓名與性別'),
			html: () => `
				<div class="by-wizard-step">
					<h5>${__('步驟三：姓名與性別（選填姓名）')}</h5>
					<div class="row">
						<div class="col-sm-6"><label>${__('姓名')}</label><input class="form-control" data-field="person_name" placeholder="${__('（選填）')}"></div>
						<div class="col-sm-6"><label>${__('性別')}</label><select class="form-control" data-field="sex"><option>男</option><option>女</option></select></div>
					</div>
					<div class="by-step-hint">${__('姓名僅作為命盤標記，不影響排盤結果。')}</div>
				</div>
			`,
		},
	];

	function _render_wizard_step(state) {
		const total = WIZARD_STEPS.length;
		const step = WIZARD_STEPS[state.step - 1];
		const $dots = page.$body.find('.by-wizard-dots');
		$dots.html(
			WIZARD_STEPS.map((s) => `<span class="${s.key === state.step ? 'active' : ''}"></span>`).join('')
		);
		page.$body.find('.by-wizard-steps').html(step.html());
		// 還原跨步驟已填值
		Object.keys(state.wizardValues).forEach((f) => {
			const $el = page.$body.find(`.by-wizard-steps [data-field="${f}"]`);
			if (!$el.length) return;
			if ($el.attr('type') === 'checkbox') $el.prop('checked', !!state.wizardValues[f]);
			else $el.val(state.wizardValues[f]);
		});
		if (state.trueSolarDefault && state.wizardValues.true_solar === undefined) {
			page.$body.find('.by-wizard-steps [data-field="true_solar"]').prop('checked', true);
		}

		const $prev = page.$body.find('.by-btn-prev');
		const $next = page.$body.find('.by-btn-next');
		$prev.toggle(state.step > 1);
		$next.text(state.step < total ? __('下一步') : __('排盤'));
	}

	function _collect_wizard_step(state) {
		const $step = page.$body.find('.by-wizard-steps');
		$step.find('[data-field]').each(function () {
			const $el = $(this);
			const field = $el.data('field');
			state.wizardValues[field] = $el.attr('type') === 'checkbox' ? ($el.is(':checked') ? 1 : 0) : $el.val();
		});
	}

	function _wizard_to_payload(state) {
		const v = state.wizardValues;
		if (!v.birth_datetime) {
			frappe.msgprint(__('請輸入公曆生辰'));
			return null;
		}
		if (v.true_solar && !v.longitude) {
			frappe.msgprint(__('真太陽時修正需提供出生地經度（東經為正）'));
			return null;
		}
		return {
			person_name: v.person_name || __('未命名'),
			sex: v.sex || '男',
			birth_datetime: String(v.birth_datetime).replace('T', ' '),
			tz_offset: v.tz_offset || 8,
			true_solar: v.true_solar ? 1 : 0,
			longitude: v.longitude || null,
		};
	}

	// --- 渲染層：結果 ---
	function _enter_detail_mode(state) {
		page.$body.find('.by-wizard-card,.by-single-card').addClass('hidden');
		page.$body.find('.by-detail-toggle').removeClass('hidden');
		_render_chart(state);
	}

	function _render_chart(state) {
		const c = state.chart;
		if (!c) return;
		const $toggle = page.$body.find('.by-detail-toggle');
		$toggle.removeClass('hidden');
		$toggle.find('.by-detail-btns .btn').removeClass('active').filter(`[data-level="${state.detailLevel}"]`).addClass('active');

		const $out = page.$body.find('.by-chart-result');
		const order = ['year', 'month', 'day', 'hour'];
		const zh = { year: '年柱', month: '月柱', day: '日柱', hour: '時柱' };
		const showTier = state.detailLevel !== '簡明';
		const showResearch = state.detailLevel === '研究';

		// ① 一句話摘要卡
		const summary = c.summary_card || {};
		const summaryHtml = `
			<div class="by-summary-card by-dark-card">
				<div class="by-headline">${frappe.utils.escape_html(summary.headline || '')}</div>
				<div class="by-subline">${frappe.utils.escape_html(summary.subline || '')}</div>
			</div>
		`;

		// ② 四柱表格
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
					<td style="font-size:20px"><span class="by-term" data-term="${gz[0]}">${gz[0]}</span><div><span class="by-god-tag">${stemGod}</span></div></td>
					<td style="font-size:20px"><span class="by-term" data-term="${gz[1]}">${gz[1]}</span><div class="by-derivation">${__('藏干')}：${hidden}</div></td></tr>`;
			})
			.join('');

		// ③ 五行分布
		const maxCount = Math.max(...Object.values(c.wuxing_distribution), 1);
		const wuxingRows = Object.entries(c.wuxing_distribution)
			.map(
				([w, n]) =>
					`<div>${w} <span class="by-wuxing-bar" style="width:${(n / maxCount) * 160}px;background:${WUXING_COLOR[w]}"></span> ${n}</div>`
			)
			.join('');

		// ④ 白話主題卡 ×3
		const topicCards = (c.topic_cards || [])
			.map((t) => {
				const tierChip = showTier ? `<span class="by-tier-chip" data-tier="${t.tier}">${TIER_CHIP_TEXT[t.tier] || t.tier}</span>` : '';
				const derivation = showResearch
					? `<details class="by-derivation"><summary>${__('這是怎麼推出來的')}</summary>${(t.derivation || []).map(frappe.utils.escape_html).join('<br>')}</details>`
					: '';
				return `
					<div class="frappe-card by-topic-card">
						<h5>${frappe.utils.escape_html(t.title || '')} ${tierChip}</h5>
						<div class="by-topic-body">${frappe.utils.escape_html(t.body || '')}</div>
						${derivation}
					</div>
				`;
			})
			.join('');

		// ⑤ 大運時間軸
		const currentAge = c.age || 0;
		const sortedCycles = (c.luck_cycles || []).slice().sort((a, b) => a.start_age - b.start_age);
		let currentIdx = -1;
		sortedCycles.forEach((lc, i) => {
			if (lc.start_age <= currentAge) currentIdx = i;
		});
		const luckCells = sortedCycles
			.map((lc, i) => {
				const nextAge = sortedCycles[i + 1] ? sortedCycles[i + 1].start_age : '';
				const isCurrent = i === currentIdx;
				const derivation = showResearch
					? `<details class="by-derivation"><summary>${__('推導')}</summary>${(lc.derivation || []).map(frappe.utils.escape_html).join('<br>')}</details>`
					: '';
				return `
					<div class="by-luck-cell ${isCurrent ? 'by-luck-current' : ''}">
						<div class="by-derivation">${lc.start_age}${nextAge !== '' ? '–' + nextAge : '+'}${__('歲')}</div>
						<div style="font-size:16px;margin:4px 0">${lc.pillar}</div>
						${isCurrent ? `<div class="by-god-tag">${__('目前')}</div>` : ''}
						${derivation}
					</div>
				`;
			})
			.join('');

		// ⑥ 研究模式：原始 JSON + 完整推導鏈
		const researchBlock = showResearch
			? `
				<div class="frappe-card" style="padding:16px">
					<h5>${__('這是怎麼算出來的（完整推導鏈）')}</h5>
					<div class="by-derivation">${frappe.utils.escape_html(c.derivation_chain.epistemic_note || '')}</div>
					<details open><summary>${__('四柱推導')}</summary><div class="by-derivation">${(c.derivation_chain.four_pillars || []).map(frappe.utils.escape_html).join('<br>')}</div></details>
					<details><summary>${__('十神機制（skip-k 引用）')}</summary><div class="by-derivation">${(c.derivation_chain.ten_gods || []).map(frappe.utils.escape_html).join('<br>')}</details>
					<details><summary>${__('原始 JSON（研究模式）')}</summary><pre style="font-size:11px;white-space:pre-wrap">${frappe.utils.escape_html(JSON.stringify(c, null, 1))}</pre></details>
				</div>
			`
			: '';

		$out.html(`
			${summaryHtml}
			${topicCards}
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('四柱')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span><span class="by-tier-chip" data-tier="T3">${__('十神')}=${TIER_CHIP_TEXT.T3}</span>` : ''}</h5>
				<table class="table by-pillar-table"><tbody>${godRows}</tbody></table>
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('五行分布')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span>` : ''}</h5>${wuxingRows}
			</div>
			<div class="frappe-card" style="padding:16px;margin-bottom:16px">
				<h5>${__('大運')} ${showTier ? `<span class="by-tier-chip" data-tier="T1">${TIER_CHIP_TEXT.T1}</span>` : ''}</h5>
				<div class="by-luck-timeline">${luckCells}</div>
			</div>
			${researchBlock}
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
		page.$body.on('click', '.by-btn-next', () => {
			_collect_wizard_step(state);
			if (state.step < WIZARD_STEPS.length) {
				state.step += 1;
				_render_wizard_step(state);
				return;
			}
			const values = _wizard_to_payload(state);
			if (!values) return;
			_load_chart(state, true, values).then((m) => {
				if (!m) return;
				_enter_detail_mode(state);
			});
		});
		page.$body.on('click', '.by-btn-prev', () => {
			_collect_wizard_step(state);
			if (state.step > 1) {
				state.step -= 1;
				_render_wizard_step(state);
			}
		});
		page.$body.on('click', '.by-btn-switch-single', (e) => {
			e.preventDefault();
			page.$body.find('.by-wizard-card').addClass('hidden');
			page.$body.find('.by-single-card').removeClass('hidden');
		});
		page.$body.on('click', '.by-btn-switch-wizard', (e) => {
			e.preventDefault();
			page.$body.find('.by-single-card').addClass('hidden');
			page.$body.find('.by-wizard-card').removeClass('hidden');
			state.step = 1;
			_render_wizard_step(state);
		});
		page.$body.on('click', '.by-btn-preview', () =>
			_load_chart(state, false, _collect_single_inputs(page)).then((m) => m && _enter_detail_mode(state))
		);
		page.$body.on('click', '.by-btn-save', () =>
			_load_chart(state, true, _collect_single_inputs(page)).then((m) => {
				if (!m) return;
				_enter_detail_mode(state);
				page.$body.find('.by-saved-name').text(__('已儲存：') + m.name);
			})
		);
		page.$body.on('click', '.by-detail-btns .btn', function () {
			state.detailLevel = $(this).data('level');
			_render_chart(state);
		});
		page.$body.on('mouseenter', '.by-tier-chip', function () {
			this.title = TIER_HINT[$(this).data('tier')] || '';
		});
	}

	// --- 協調層工具（讀單頁表單，無業務邏輯） ---
	function _collect_single_inputs(page) {
		const get = (f) => page.$body.find(`.by-single-card [data-field="${f}"]`);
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
