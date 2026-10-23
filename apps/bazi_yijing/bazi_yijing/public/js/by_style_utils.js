/* 共用樣式注入工具（仿 Frappe-MIS page_style_utils.js SSOT 模式）
 * 各 Desk Page 的 _inject_styles() 統一呼叫 bazi_yijing.injectPageStyles(id, css)，
 * 以 style id 防重複注入。 */
window.bazi_yijing = window.bazi_yijing || {};

window.bazi_yijing.injectPageStyles = function (styleId, cssText) {
	if (document.getElementById(styleId)) {
		return;
	}
	const style = document.createElement("style");
	style.id = styleId;
	style.textContent = cssText;
	document.head.appendChild(style);
};
