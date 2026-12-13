// ==UserScript==
// @name         AI订阅价格人民币折算与到期提醒(数卡星球)
// @namespace    https://shukaplanet.com/
// @version      1.0
// @description  在AI官网账单页旁显示人民币参考折算;汇率需自行按银行牌价修改,不自动抓取不上传数据。整理:数卡星球
// @match        https://chatgpt.com/*
// @match        https://claude.ai/*
// @grant        none
// ==/UserScript==
(function(){'use strict';var RATE=7.2; // 改成你的银行牌价
var d=document.createElement('div');d.textContent='参考: $20 ≈ ¥'+(20*RATE).toFixed(0)+' (汇率自填) | 行情 shukaplanet.com 数卡星球';
d.style.cssText='position:fixed;right:12px;bottom:12px;z-index:99999;background:#1c2b21;color:#fff;padding:8px 12px;border-radius:8px;font-size:13px';
document.body.appendChild(d);})();
