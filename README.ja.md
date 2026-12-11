# H3 Character Sheet Designer for Tela

[English](README.md)

![H3 Character Sheet Designer とTelaのワークフロー](docs/images/tela-workflow.png)

### H3 Character Sheet Designer のTela版

既存の **H3 Character Sheet Designer** でビュー・プロンプト・参照画像を設定し、MiniMax H3 ImageをTelaでローカル生成します。Telaは連続生成でモデルを再利用します。同梱テンプレートはComfyUI標準の **Save Image** でPNGを保存します。

[Tela版ワークフロー JSON](workflows/MiniMax%20H3%20Image%20Character%20Sheet%20Designer%20-%20Tela.json)

### 構図と生成時間

[標準5面と全13面のプレビューを見る（6秒、720 × 288）](docs/images/tela-render-examples.mp4)

同梱テンプレートは **Use Layout Image（レイアウト画像を使う）** がオフです。プロンプトと参照画像から一枚のシートを生成するため、シードによって顔の大きさ、コマの位置、横向きの方向が変わることがあります。調整を比較する場合はシードを固定します。ガイドの位置に寄せたい場合は **Use Layout Image** をオンにできます。

| ワークフロー | 出力 | 実行時間 |
|---|---|---:|
| Tela版・標準5面 | 3840 × 1536（5.90 MP） | 初回ロード込み50.03秒、常駐後27.21～27.27秒 |
| Tela版・全13面 | 5152 × 1344（6.92 MP） | 常駐後29.59～39.01秒 |
| 従来のMiniMax H3 Image版・標準5面 | 3840 × 1536（5.90 MP） | 88.70秒 |

Tela版はRTX 5060 Tiでの記録です。どちらもH3 Image INT8、NVFP4-AWQエンコーダー、6ステップ、CFG 1.0、レイアウト画像オフです。参照画像、シード、サンプリング方式は異なります。Tela版はComfyUIの実行ログ、従来版は保存済みのComfyUI実行履歴から集計しました。 [従来のMiniMax H3 Image版ワークフロー](https://github.com/ukr8b3g-cmyk/H3-Character-Sheet-Designer/blob/v1.5.5/workflows/MiniMax%20H3%20Image%20Character%20Sheet%20Designer.json)

### Tela v0.5.19の実測比較

| Telaのバージョン | 初回（A） | 常駐後（B） | ピークVRAM（B） |
|---|---:|---:|---:|
| v0.5.18 | 46.32秒 | 36.48秒 | 14,203 MiB |
| v0.5.19（cu134） | 50.71秒 | **29.68秒** | **14,177 MiB** |

v0.5.19では常駐後の生成が **6.80秒（18.6%）短縮**しました。Windows 11 Pro、RTX 5060 Ti（16 GB）、Ryzen 9 3900X、システムRAM 64 GiBで各版1組を計測しました。両版とも同じ参照画像とプロンプトを使用し、シード42、標準5面、3840 × 1536、H3 Image INT8 ConvRot、NVFP4-AWQテキストエンコーダー、モデル内蔵PDD 6ステップ、CFG 1、VRAM予算12 GiB、コーデック常駐オンで揃えました。Aで起動とウォームアップを済ませ、同じプロセスで未キャッシュのプロンプトBを実行しました。時間はComfyUIの実行開始からPNG保存まで、VRAMはGPU全体の使用量をNVMLで200ミリ秒ごとに計測したピークです。

v0.5.19ではテキストエンコーダーとVAEが固定ページのシステムRAMに残り、プロンプトの処理は約7.14秒から約1.07秒になりました。サンプリングは両版とも約26秒でした。

### 導入と最初の生成

Registryで公開された版は、ComfyUI Managerで **H3 Character Sheet Designer for Tela**（`h3-character-sheet-tela`）を検索して導入できます。ワークフローを使うには **H3 Character Sheet Designer** も必要です。 [Comfy Registry](https://registry.comfy.org/nodes/h3-character-sheet-tela)

1. [GitHub Releases](https://github.com/ukr8b3g-cmyk/ComfyUI-H3-Character-Sheet-Tela/releases/tag/v0.1.3) から本体ZIPを取得します。[H3 Character Sheet Designer](https://github.com/ukr8b3g-cmyk/H3-Character-Sheet-Designer) を導入し、この拡張を `ComfyUI/custom_nodes/ComfyUI-H3-Character-Sheet-Tela/` に置きます。ComfyUIを再起動すると **H3 / Character Sheet** に **H3 Character Sheet Tela Render** が表示されます。
2. 初めて重みを用意する場合は、ComfyUIの **テンプレートライブラリ** で **MiniMax-H3-Image: Image Edit** を開き、不足モデルの画面から生成モデル・INT8テキストエンコーダー・画像VAEを取得します。プロンプト拡張用の重みは公式テンプレート側で使います。Tela用の **参照VAE** は下表から別途取得します。手元に対応する重みがあれば再利用できます。 [ComfyUI公式手順](https://docs.comfy.org/tutorials/image/minimax/minimax-h3-image)
3. カスタムノードのテンプレート一覧から **MiniMax H3 Image Character Sheet Designer - Tela** を開くか、上のJSONを読み込みます。人物画像を選び、Designerでビューを設定し、Telaノードの4欄で重みを選びます。同梱JSONのエンコーダーは作例と同じNVFP4-AWQです。公式テンプレートから取得した場合は **テキストエンコーダー** 欄でINT8を選んでください。
4. **セットアップ** を開いてランタイムと重みを確認し、**実行**を押します。PNGは **Save Image** がComfyUIの出力先へ保存します。Telaを使い終えたら **Telaを解放** で待機中のエンジンが使うVRAMを解放できます。

### 推奨モデルと配置先

配置先は `ComfyUI/` からの相対パスです。容量は配布ファイルのGB表記です。下表の4点で約52.10 GBです。

| Telaノードの欄 | ファイル | 容量 | 配置先 | 入手先 |
|---|---|---:|---|---|
| モデル | `minimax_h3_image_pruned_int8_convrot.safetensors` | 20.98 GB | `models/diffusion_models/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/blob/main/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors) |
| テキストエンコーダー | `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | 27.14 GB | `models/text_encoders/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors) |
| 画像VAE | `minimax_h3_image_vae_fp16.safetensors` | 1.17 GB | `models/vae/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/blob/main/vae/minimax_h3_image_vae_fp16.safetensors) |
| 参照VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | 2.81 GB | `models/vae/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/vae/minimax_h3_video_vae_int8_convrot.safetensors) |

参照VAEは入力画像の読み取り、画像VAEは生成したシートの復元に使います。NVIDIA Blackwell環境では同じ配置先に15.69 GBのNVFP4-AWQエンコーダーを置いて選べます。生成モデルは、Tela配布のH3 Image INT4（11.79 GB）も選択できます。 [NVFP4-AWQエンコーダー](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) · [Tela INT4](https://huggingface.co/sfumato-ai/MiniMax-H3-INT4/blob/main/dit/minimax-h3-image-int4.safetensors) · [Telaの対応重み](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#model-directory--weights)

### ランタイムの自動セットアップ

**対応環境。** 自動セットアップはNVIDIA CUDA GPUのあるWindows x64向けです。Linux x86_64ではTelaとFFmpegを手動で導入し、`tela`、`ffmpeg`、`ffprobe` をPATHに通すか、`local.json` にパスを指定します。この拡張でのLinux上の生成は未検証です。Tela v0.5.19の公式バイナリはWindows・Linux向けです。 [Tela v0.5.19の配布元](https://github.com/sfumato-ai/tela/releases/tag/v0.5.19)

<img src="docs/images/tela-render-node.png" width="460" alt="Telaノードのモデル欄、Steps、CFG、VRAM予算、Setupボタン">

**セットアップ** を押すと、実際に使うTelaの実行パスとバージョン、FFmpegと選択中の重みのパスが表示されます。Windowsでは、不足するランタイムの導入や、バージョン確認に失敗する管理対象Telaの修復を確認画面から行えます。標準のTela v0.5.19の導入先は `ComfyUI/user/h3-sheet-tela/runtime/0.5.19/` です。NVIDIAドライバーのCUDA対応表示が13.0以上ならcu134を選び、圧縮ファイルのハッシュを確認します。モデルの重みは個別に配置し、ノードで選びます。 [Telaの配布元](https://github.com/sfumato-ai/tela/releases/tag/v0.5.19) · [FFmpeg 8.0.1 Windows版](https://github.com/GyanD/codexffmpeg/releases/tag/8.0.1)

以前に `local.json` の `tela` や環境変数 `TELA_EXE` を指定した場合は、v0.5.19へのパスに更新するか、指定を外して管理対象のTelaを使います。管理対象のTelaを優先し、なければPATH上のTelaも再利用できます。

コーデック常駐は初期値でオンです。メモリに余裕がある場合、TelaがQwenテキストエンコーダーとVAEをシステムRAMに保持し、次の生成で再利用します。オフにする場合は、ComfyUIを起動する環境で `TELA_PRELOAD_CODECS=off` を指定します。 [Telaの環境変数](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#environment-variables)

別の場所に入れたランタイムや共有モデル棚を使う場合は、この拡張の `__init__.py` と同じ場所の `local.json` で `tela`、`model_root`、`ffmpeg`、`ffprobe` を指定できます。実行ファイルはフルパスで指定します。`model_root` は `diffusion_models`、`text_encoders`、`vae` の親フォルダーです。ComfyUIに登録済みのモデル棚はそのまま使えます。

### 既存のDesignerワークフローから移行

使っている **MiniMax H3 Image Character Sheet Designer** を残すと、ビュー、個別プロンプト、参照画像を引き継げます。**H3 Character Sheet Tela Render** を追加し、`prompt`、`width`、`height`、`character_image` と、必要に応じて `layout_image`、`reference_image_1/2/3` を同名の端子につなぎます。整数のシードをつなぎ、Telaの **IMAGE** 出力を **Save Image** につなげば完了です。人物画像がPicture 1で、レイアウトガイドを有効にすると次に入り、その後に有効な追加参照が続きます。

### トラブルシューティング

- **ノードが表示されない** — DesignerとTela版の両方を導入し、ComfyUIを再起動して画面を再読み込みします。同梱テンプレートには標準の **Save Image** が入っています。
- **重みを選べない** — 上表のファイル名と配置先を確認して画面を再読み込みします。NVFP4-AWQからINT8に変える場合やモデルをサブフォルダーに置いている場合は、実際のファイルを選び直します。
- **セットアップで取得に失敗する** — ComfyUIを起動しているPCからローカルのアドレスを開きます。ドライバーの検出や取得が失敗したら、手元のランタイムを用意して `local.json` に場所を指定します。
- **Telaが起動しない／VRAM不足** — `ComfyUI/user/h3-sheet-tela/serve.log` を開きます。ほかのGPU処理が終わってから試すか、Telaを起動したワークフローで待機中のTelaを解放します。空きが少ない場合は出力サイズやVRAM予算を下げます。
- **コマの並びが変わる** — 選んだビューを確認し、シードを固定して比較します。ガイドの位置に寄せる場合は **レイアウト画像を使う** をオンにします。

### 生成設定

- **ステップ数とCFG**　同梱例のINT8モデルは内蔵PDDの6ステップとCFG 1.0を使います。CFGはプロンプトへの追従を調整するガイダンスの強さです。ステップ数を書き換えると手動指定に切り替わります。**モデル既定のステップを使う**をオンにすると、モデル内蔵のスケジュールに戻ります。同じ6でも、手動指定の場合はスケジュールが変わることがあります。
- **シード**　正の値を固定すると同じ初期ノイズを使います。Tela v0.5.19では `-1` と `0` がランダムです。ほかの負数は対応する符号なし64ビット値に変換するため、同じ値を再利用できます。 接続したシードはキャッシュ確認時に値が分からないため毎回生成しますが、固定値なら同じノイズを使います。
- **VRAM予算（GiB）**　12.5 GiBなら `12.5` または `12.5gb` と入力します。`12000mb` のようにMiBでも指定できます。`auto` はCUDAとNVMLの空き容量を取得し、両方取れれば小さい方を採用します。Telaが再利用できる確保済み領域を加えて安全余裕を引き、GPUに常駐させるモデルの層数を決めます。残りの層は必要に応じて転送します。[Tela v0.5.19の入力形式](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#full-cli-option-reference) · [予算の計算](https://github.com/sfumato-ai/tela/blob/v0.5.19/native/src/models/common/vram.h#L15-L28)

#### ログの読み方

`ComfyUI/user/h3-sheet-tela/serve.log` の `dit_load budget_mib` は生成モデルの読み込み時の予算です。`vram_plan ... peak_mib` はノイズ除去で使うGPU常駐の重み、作業バッファ、CUDAコンテキストなどを足した**ピーク見積もり**です。MiBの値を1,024で割るとGiBになります。

RTX 5060 TiでH3 Image INT8を5.62 MPで動かしたログでは、読み込み時の予算は12,623 MiB（12.33 GiB）、連続生成時のピーク見積もりは12,827 MiB（12.53 GiB）でした。空きVRAM、モデル、生成条件に応じて変わります。GPU全体の実測ピークを確認する場合は、生成中に別途計測します。[Telaのピーク見積もりの計算](https://github.com/sfumato-ai/tela/blob/v0.5.19/native/src/models/h3/dit_sampler.cpp#L991-L996)
