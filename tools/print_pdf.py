#!/usr/bin/env python3
'''Create a print-friendly HTML source for the PDF; use Chrome print-to-PDF on that file.'''
from pathlib import Path
from html.parser import HTMLParser
from html import escape
import argparse
class Toc(HTMLParser):
    def __init__(self):
        super().__init__();self.toc=False;self.anchor=None;self.links=[];self.level=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='nav' and a.get('id')=='toc': self.toc=True
        if self.toc and tag=='a': self.anchor=a.get('href');self.caption=[]
    def handle_data(self,data):
        if self.toc and self.anchor: self.caption.append(data)
    def handle_endtag(self,tag):
        if self.toc and tag=='a' and self.anchor: self.links.append((self.anchor,''.join(self.caption)));self.anchor=None
        if self.toc and tag=='nav':self.toc=False
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('output',type=Path);out=p.parse_args().output
s=(ROOT/'index.html').read_text();t=Toc();t.feed(s)
cover='''<div class="print-cover"><p class="print-label">第一卷 · 0.5 试读本</p><h1>普通人的赚钱指南</h1><p class="print-subtitle">从第一笔收入到重新开始</p><p>古文 · 真实案例 · 实证研究 · 行动卡</p><p>2026-12-29<br>《普通人的赚钱指南》编写组</p><p>本书尚未经独立学术与行业全面审稿。<br>教学演算与行动建议不能作为个人收益承诺。</p></div><div class="print-toc"><h1>目录</h1><ol>'''+''.join(f'<li><a href="{escape(h)}">{escape(c)}</a></li>' for h,c in t.links)+'''</ol></div>'''
css='''<style>@page{size:A4;margin:17mm 16mm 16mm;@bottom-center{content:counter(page);font:9pt sans-serif;color:#68776f}}@media print{.print-cover{padding-top:48mm;break-after:page}.print-cover h1{font-size:30pt;color:#154c42}.print-cover p{font-size:13pt;line-height:1.8}.print-cover .print-label{font-size:11pt;letter-spacing:.12em;color:#983f23}.print-subtitle{font-weight:700}.print-toc{break-after:page;font-size:10.5pt;line-height:1.5}.print-toc h1{font-size:23pt}.print-toc li{margin:2mm 0}.print-toc a{color:#243834;text-decoration:none}article{font-size:10.8pt;line-height:1.65}article h1{font-size:19pt}article h2{font-size:14pt;margin:1.2em 0 .45em}article h3{font-size:12pt}article p,article li{margin:.55em 0}table{table-layout:auto;width:100%;max-width:100%;font-size:8.3pt;line-height:1.4}td,th{overflow-wrap:anywhere;word-break:break-word}table thead{display:table-header-group}a{color:#154c42}p,li{orphans:2;widows:2}.layout{max-width:none}article{break-before:auto!important;margin-top:7mm}article .part{break-after:avoid}article:first-of-type{margin-top:0}}@media screen{.print-cover,.print-toc{display:none}}</style>'''
s=s.replace('</head>',css+'</head>').replace('<main>','<main>'+cover);out.write_text(s)
