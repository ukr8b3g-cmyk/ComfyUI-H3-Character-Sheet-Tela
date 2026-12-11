# H3 Character Sheet Designer for Tela

[日本語](README.ja.md)

![H3 Character Sheet Designer connected to Tela in ComfyUI](docs/images/tela-workflow.png)

## Overview

This is the **Tela edition of H3 Character Sheet Designer** for MiniMax H3 Image in ComfyUI. The Designer supplies the views, prompts and image references. Tela renders the sheet locally and stays loaded between runs. The included template saves PNGs with the standard **Save Image** node.

[Download the Tela workflow JSON](workflows/MiniMax%20H3%20Image%20Character%20Sheet%20Designer%20-%20Tela.json)

### Layout and render times

[Watch the 5-view and 13-view examples (6 s, 720 × 288)](docs/images/tela-render-examples.mp4)

The included template starts with **Use Layout Image** off. The model arranges the whole sheet from the prompt and character reference, so portrait size, panel placement and viewing direction can vary with the seed. Use a fixed seed to compare changes. The Designer can also send its layout guide when you turn **Use Layout Image** on.

| Workflow | Output | Elapsed time |
|---|---|---:|
| Tela, standard 5 views | 3840 × 1536 (5.90 MP) | 50.03 s including initial engine load, 27.21–27.27 s with Tela loaded |
| Tela, all 13 views | 5152 × 1344 (6.92 MP) | 29.59–39.01 s with Tela loaded |
| Original MiniMax H3 Image Designer, standard 5 views | 3840 × 1536 (5.90 MP) | 88.70 s |

The Tela runs used an RTX 5060 Ti. Both workflows used the H3 Image INT8 checkpoint, NVFP4-AWQ encoder, 6 steps, CFG 1.0 and Layout Image off. They used different references, seeds and sampling paths. Tela times come from the ComfyUI execution log. The original workflow time comes from its saved ComfyUI execution history. [Original MiniMax H3 Image workflow](https://github.com/ukr8b3g-cmyk/H3-Character-Sheet-Designer/blob/v1.5.5/workflows/MiniMax%20H3%20Image%20Character%20Sheet%20Designer.json)

## Installation and use

### Tela v0.5.19 benchmark

| Tela version | First run (A) | Resident run (B) | Peak GPU VRAM (B) |
|---|---:|---:|---:|
| v0.5.18 | 46.32 s | 36.48 s | 14,203 MiB |
| v0.5.19 (cu134) | 50.71 s | **29.68 s** | **14,177 MiB** |

The resident run took **6.80 s less (18.6%)** on v0.5.19. One A/B sequence was measured per version on Windows 11 Pro, with an RTX 5060 Ti (16 GB), a Ryzen 9 3900X and 64 GiB of system RAM. Both versions used the same reference image, matching prompts across versions, seed 42, the standard five-view sheet at 3840 × 1536, H3 Image INT8 ConvRot, the NVFP4-AWQ text encoder, six model-defined PDD steps, CFG 1, a 12 GiB VRAM budget and codec preloading enabled. Prompt A warmed up each server. Prompt B was new to the prompt cache and ran in the same server process. Times cover ComfyUI execution through PNG save. NVML sampled GPU-wide VRAM every 200 ms.

On v0.5.19, Tela reported that the auxiliary weights remained in pinned system RAM. Prompt encoding took about 1.07 s, down from 7.14 s with v0.5.18. Sampling took about 26 s on both versions.

### Install the nodes

When the Registry package is available, search ComfyUI Manager for **H3 Character Sheet Designer for Tela** (`h3-character-sheet-tela`). Install **H3 Character Sheet Designer** as well to use the bundled workflow. [Comfy Registry](https://registry.comfy.org/nodes/h3-character-sheet-tela)

1. Download the extension ZIP from [GitHub Releases](https://github.com/ukr8b3g-cmyk/ComfyUI-H3-Character-Sheet-Tela/releases/tag/v0.1.3). Install the [H3 Character Sheet Designer](https://github.com/ukr8b3g-cmyk/H3-Character-Sheet-Designer) dependency and place this extension in `ComfyUI/custom_nodes/ComfyUI-H3-Character-Sheet-Tela/`. Restart ComfyUI. **H3 Character Sheet Tela Render** appears under **H3 / Character Sheet**.
2. For a fresh install, open ComfyUI's **Template Library** and search for **MiniMax-H3-Image: Image Edit**. Use its missing-model dialog to get the diffusion model, INT8 text encoder and Image VAE. Its prompt expander is specific to the official workflow. Get the **Reference VAE** separately from the table below. Existing compatible weights can be reused. [Official ComfyUI instructions](https://docs.comfy.org/tutorials/image/minimax/minimax-h3-image)
3. Open **MiniMax H3 Image Character Sheet Designer - Tela** from the custom node templates, or open the JSON linked above. Load a character image, choose the views in the Designer and select the four files in the Tela node. The included JSON selects the NVFP4-AWQ encoder used in the example. Select the INT8 encoder in **Text encoder** if you used the official template to download it.
4. Click **Setup** and check the result. Queue the workflow when setup has found the runtime and weights. **Save Image** writes the PNG to ComfyUI's output directory. Use **Release Tela** to free VRAM while Tela is idle.

### Model downloads

The four rows below are the recommended starting point. Paths are relative to `ComfyUI/`. Sizes are decimal GB on disk. The recommended set totals about 52.10 GB.

| Tela field | File | Size | Folder | Download |
|---|---|---:|---|---|
| Model | `minimax_h3_image_pruned_int8_convrot.safetensors` | 20.98 GB | `models/diffusion_models/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/blob/main/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors) |
| Text encoder | `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | 27.14 GB | `models/text_encoders/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors) |
| Image VAE | `minimax_h3_image_vae_fp16.safetensors` | 1.17 GB | `models/vae/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3-Image/blob/main/vae/minimax_h3_image_vae_fp16.safetensors) |
| Reference VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | 2.81 GB | `models/vae/` | [Comfy-Org](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/vae/minimax_h3_video_vae_int8_convrot.safetensors) |

The Reference VAE encodes source images, while the Image VAE decodes the finished sheet. On NVIDIA Blackwell hardware you can select the 15.69 GB NVFP4-AWQ text encoder in the same text encoder folder. Tela also offers an 11.79 GB H3 Image INT4 checkpoint for the diffusion model folder. [NVFP4-AWQ encoder](https://huggingface.co/Comfy-Org/MiniMax-H3/blob/main/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors) · [Tela INT4 checkpoint](https://huggingface.co/sfumato-ai/MiniMax-H3-INT4/blob/main/dit/minimax-h3-image-int4.safetensors) · [Tela weight reference](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#model-directory--weights)

### Automatic runtime setup

**Platforms.** The automatic runtime installer runs on Windows x64 with an NVIDIA CUDA GPU. On Linux x86_64, install Tela and FFmpeg manually, then put `tela`, `ffmpeg` and `ffprobe` on PATH or set their paths in `local.json`. Linux generation with this extension has yet to be verified. Tela v0.5.19 provides Windows and Linux CUDA builds. [Tela v0.5.19 downloads](https://github.com/sfumato-ai/tela/releases/tag/v0.5.19)

<img src="docs/images/tela-render-node.png" width="460" alt="Tela node model fields, Steps, CFG, VRAM budget and Setup button">

**Setup** shows the Tela executable path and version, along with the paths to FFmpeg and your selected weights. On Windows, confirm the prompt to install missing components or repair a managed Tela installation that fails its version check. An explicitly configured Tela executable is not replaced automatically. The managed Tela v0.5.19 is installed under `ComfyUI/user/h3-sheet-tela/runtime/0.5.19/`. Setup selects cu134 when the NVIDIA driver reports CUDA 13.0 or later and verifies the archive hash. Download model weights separately and select them in the node. [Tela downloads](https://github.com/sfumato-ai/tela/releases/tag/v0.5.19) · [FFmpeg 8.0.1 Windows builds](https://github.com/GyanD/codexffmpeg/releases/tag/8.0.1)

If you previously set `tela` in `local.json` or set `TELA_EXE`, update that path to v0.5.19 or clear the override to use the managed installation. Setup uses the managed runtime ahead of PATH and can reuse a PATH installation when the managed runtime is absent.

The node requests codec preloading by default. Tela can keep the Qwen text encoder and VAEs in system RAM between runs when the memory budget allows. To opt out, set `TELA_PRELOAD_CODECS=off` in the environment that starts ComfyUI. [Tela environment variables](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#environment-variables)

For an existing installation outside the default search locations, set `tela`, `model_root`, `ffmpeg` or `ffprobe` in `local.json` next to this extension's `__init__.py`. Executable entries take full paths. `model_root` points to the directory containing `diffusion_models`, `text_encoders`, and `vae`. ComfyUI's registered model folders are picked up automatically.

### Move an existing Designer workflow to Tela

Keep the existing **MiniMax H3 Image Character Sheet Designer** node to reuse its views, part prompts and references. Add **H3 Character Sheet Tela Render**, wire `prompt`, `width`, `height`, `character_image` and the optional `layout_image` and `reference_image_1/2/3` to the matching inputs. Connect an integer seed and send Tela's **IMAGE** output to **Save Image**. The character is Picture 1. The layout guide follows it when enabled, then any active additional references.

### Troubleshooting

- **A node is missing** — Install both extensions, restart ComfyUI, and reload the page. The template uses ComfyUI's standard **Save Image**.
- **A weight is missing from the dropdown** — Check the folder and filename in the table. Reload ComfyUI and choose the local file, especially when switching from NVFP4-AWQ to INT8 or using a custom model subfolder.
- **Setup asks to install components** — Open ComfyUI from its local address on the machine running the server and confirm the download. If the driver check or download fails, install the runtime components separately and enter the paths in `local.json`.
- **Tela does not become ready or reports out of memory** — Read `ComfyUI/user/h3-sheet-tela/serve.log`. Wait for other GPU jobs to finish, or release an idle Tela instance in the workflow that started it. If memory remains tight, try a smaller output size or a lower VRAM budget.
- **The layout changes between runs** — Check the selected views and fix the seed while comparing. Enable **Use Layout Image** when you want the generated layout to follow the guide more closely.

### Generation settings

- **Steps and CFG.** The supplied INT8 configuration uses six model-defined PDD steps and CFG 1.0. CFG controls guidance strength. Editing Steps switches to a manual step count. Turn on **Use model schedule** to use the checkpoint's schedule again. The same numeric step count can produce a different schedule when specified manually.
- **Seed.** Use a fixed positive seed to repeat the starting noise. Tela v0.5.19 treats −1 and 0 as random on every queued render. Other negative integers are converted to unsigned 64-bit seeds. A linked seed always re-renders because ComfyUI cannot read the linked value during cache checks; a fixed linked seed still starts from the same noise.
- **VRAM budget (GiB).** Enter `12.5` or `12.5gb` for 12.5 GiB, or use a suffix such as `12000mb` for 12,000 MiB. With `auto`, Tela takes the smaller of the CUDA and NVML free-memory readings when both are available, adds reusable VRAM it already owns, and reserves a safety margin. Tela then chooses how many model layers to keep on the GPU and streams the others as needed. [Tela v0.5.19 options](https://github.com/sfumato-ai/tela/blob/v0.5.19/docs/cli.md#full-cli-option-reference) · [Budget calculation](https://github.com/sfumato-ai/tela/blob/v0.5.19/native/src/models/common/vram.h#L15-L28)

#### Reading the VRAM log

Open `ComfyUI/user/h3-sheet-tela/serve.log`. `dit_load budget_mib` is the budget calculated while loading the diffusion model. `vram_plan ... peak_mib` is the estimated peak for a denoising plan. It includes model blocks kept on the GPU, working buffers, and an allowance for the CUDA context. Divide MiB by 1,024 to get GiB.

For one H3 Image INT8 run on an RTX 5060 Ti at 5.62 MP, the load budget was 12,623 MiB (12.33 GiB) and a subsequent generation plan reported 12,827 MiB (12.53 GiB). Figures depend on available memory, the model, and the generation workload. A monitored GPU peak requires a separate measurement. [Tela's peak estimate](https://github.com/sfumato-ai/tela/blob/v0.5.19/native/src/models/h3/dit_sampler.cpp#L991-L996)

## 日本語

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
