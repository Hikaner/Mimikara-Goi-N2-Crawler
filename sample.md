## structure

### html
```html
<div class="ykhp-protected-content" data-ykhp="..." style="...">
	<!-- Nhóm nút thao tác -->
	<a class="button furigana_button hienbtn" href="#">Hiện Chi Tiết</a>
	<a class="button furigana_button anbtn" href="#">Ẩn Chi Tiết</a>
	<a class="button furigana_button nghescriptbtn" href="#">Chỉ Script Nghe</a>

	<!-- Audio player -->
	<div class="ppq-audio-player">
		<audio controls preload="none" class="audio-hidden">
			<source src="/Audio/.../x.mp3" type="audio/mpeg">
		</audio>
		<div class="play-pause-btn"><a class="play-pause-icon"></a></div>
		<div class="player-time player-time-current">00:00</div>
		<div class="player-time player-time-duration">...</div>
		<div class="player-bar">
			<div class="player-bar-loaded"></div>
			<div class="player-bar-played"></div>
		</div>
	</div>

	<!-- Hướng dẫn -->
	<p>Hướng dẫn...</p>

	<!-- Danh sách từ vựng lặp lại theo từng mục -->
	<div class="boxtv">
		<div class="tuvung">{index}. <b><ruby>{kanji}<rt>{reading}</rt></ruby></b></div>
		<div class="hanviet1|hanviet2">{hanviet}</div>
		<div class="nghia1|nghia2">{vietnamese_meaning}</div>

		<div class="vidubox" style="display: none|block;">
			<div class="tuvung">
				<div class="viduseq">1.</div>
				{jp_sentence_with_ruby}
			</div>
			<div class="nghiavidu">{vi_sentence}</div>

			<div class="vidunotfirst">
				<!-- lặp lại ví dụ 2..n -->
				<div class="tuvung"><div class="viduseq">2.</div>{jp_sentence}</div>
				<div class="nghiavidu">{vi_sentence}</div>

				<!-- liên quan / tổ hợp / đồng nghĩa -->
				<div class="tuvung"><span class="lienquan">合|類|連</span> {related_expr}</div>
				<div class="nghiavidu">{related_meaning}</div>
			</div>
		</div>
	</div>

	<!-- Có thể có block share buttons ở cuối -->
	<div class="essb_...">...</div>
</div>
```


### json
```json
{
	"root": {
		"selector": ".ykhp-protected-content",
		"attrs": ["data-ykhp", "style"]
	},
	"controls": {
		"showDetailBtn": ".hienbtn",
		"hideDetailBtn": ".anbtn",
		"scriptOnlyBtn": ".nghescriptbtn"
	},
	"audio": {
		"container": ".ppq-audio-player",
		"source": "audio source[type='audio/mpeg']::attr(src)",
		"currentTime": ".player-time-current",
		"duration": ".player-time-duration"
	},
	"guide": "p:first-of-type",
	"entries": {
		"itemSelector": ".boxtv",
		"fields": {
			"term": ".tuvung > b, .tuvung > b ruby",
			"hanviet": ".hanviet1, .hanviet2",
			"meaning": ".nghia1, .nghia2",
			"examplesContainer": ".vidubox",
			"examples": {
				"sentenceBlocks": ".vidubox .tuvung",
				"order": ".viduseq",
				"jpSentence": "full text/ruby text in .tuvung",
				"viSentence": "nearest next .nghiavidu"
			},
			"related": {
				"tag": ".lienquan",
				"expression": "text in .tuvung after .lienquan",
				"meaning": "nearest next .nghiavidu"
			}
		}
	},
	"optional": {
		"shareBlock": "[class*='essb_']"
	}
}
```