// Copyright (c) 2026, Yippine
// daily-hexagram：每日一卦（回訪機制）。全站確定性同卦（見 _daily_api.py），文案是反思提問，非吉凶斷言。
frappe.pages['daily-hexagram'].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('今日一卦'),
		single_column: true,
	});
	page.$body = $(page.body);

	let state = {
		data: null,
		isLoading: false,
	};

	const API = 'bazi_yijing.bazi_yijing.page.daily_hexagram._daily_api.';

	function _init_page(state) {
		_render_shell(page, state);
		_bind_events(page, state);
		_load_daily(state).then((data) => _render_daily(data, state));
	}

	// --- 資料層 ---
	function _load_daily(state) {
		if (state.isLoading) return Promise.resolve(null);
		state.isLoading = true;
		return frappe
			.call({ method: API + 'get_daily' })
			.then((r) => {
				state.data = r.message;
				return r.message;
			})
			.always(() => {
				state.isLoading = false;
			});
	}

	// renderHexLines(hexInt, {movingMask, size}) → SVG 字串（內聯複製自 yijing_cast.js）。
	// bit0（初爻）在最下；陽爻=實線一條、陰爻=中斷兩段；一般爻用 currentColor。
	function renderHexLines(hexInt, opts) {
		opts = opts || {};
		const size = opts.size || 60;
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

	// --- 渲染層 ---
	function _render_shell(page, state) {
		page.$body.html(`
			<div class="page-main-content" style="padding:16px;max-width:720px;margin:0 auto">
				<div class="by-daily-loading text-muted">${__('讀取今日卦象中...')}</div>
				<div class="by-daily-body" style="display:none"></div>
			</div>
			<div class="page-side-panel hidden"></div>
			<style>
				.by-daily-date{text-align:center;font-size:13px;margin-bottom:10px}
				.by-daily-figure{text-align:center;margin:8px 0 18px}
				.by-daily-figure svg{margin:0 auto}
				.by-daily-name{font-size:26px;font-weight:600;margin-top:10px}
				.by-daily-trigrams{display:flex;justify-content:center;gap:24px;margin-top:8px;font-size:13px}
				.by-daily-prompt{border-left:3px solid var(--primary,#7c3aed);padding:10px 14px;margin:12px 0;background:var(--bg-light-gray,#fafafa)}
				.by-daily-links{display:flex;gap:10px;justify-content:center;margin-top:18px;flex-wrap:wrap}
			</style>
		`);
	}

	function _trigram_sentence(t) {
		return `${t.symbol}${t.name}（${t.nature}·${t.word}）`;
	}

	function _render_daily(data, state) {
		if (!data) return;
		page.$body.find('.by-daily-loading').hide();
		const svg = renderHexLines(data.n, { size: 90 });
		const prompts = (data.reflection_prompts || [])
			.map((p) => `<div class="by-daily-prompt">${frappe.utils.escape_html(p)}</div>`)
			.join('');

		page.$body.find('.by-daily-body').html(`
			<div class="by-dark-card" style="padding:20px">
				<div class="by-daily-date by-muted">${frappe.datetime.str_to_user(data.date)}</div>
				<div class="by-daily-figure">
					${svg}
					<div class="by-daily-name">${frappe.utils.escape_html(data.name)}</div>
					<div class="by-daily-trigrams by-muted">
						<span>${__('上卦')}：${_trigram_sentence(data.upper)}</span>
						<span>${__('下卦')}：${_trigram_sentence(data.lower)}</span>
					</div>
				</div>
				<h6>${__('今天，留給自己兩個問題')}</h6>
				${prompts}
				<div class="by-daily-links">
					<a class="btn btn-default btn-sm" href="/app/hexagram-lattice">${__('想深入這一卦？')}</a>
					<a class="btn btn-default btn-sm" href="/app/yijing-cast">${__('帶著自己的問題起一卦')}</a>
				</div>
			</div>
		`).show();
	}

	function _bind_events(page, state) {
		// 本頁無互動事件（唯讀反思卡），保留空層以符合函式分層慣例
	}

	_init_page(state);
};
