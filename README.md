# TUTAR Studio

Compare AI video models in one chat. TUTAR uses recorded tests to show how well each model preserves a character or follows a prompt.

## Live Studio

**[Open the live demo](https://tree-stays-oops-modification.trycloudflare.com/)** · [Watch the 35-second video](https://raw.githubusercontent.com/Biontra/tutar-studio/main/docs/media/studio-demo-week5.mp4)

The live demo needs no sign-in or download. If the temporary host is offline, the video still works.

**Try asking:** “Wan 3.0’ın TUTAR’da genel karakteri koruma oranı kaç?”

You can also compare two models, check credits, or upload a reference image and a short clip. Clip analysis inspects sampled frames, not the whole video or its audio.

## Training and evaluation

- **Qwen:** Format errors fell from 13 to 1; correct tool selection fell from 9/12 to 6/12.
- **Llama:** Correct tool selection rose from 0/12 to 4/12.
- **Studio:** Verified data lookup answered 12/12 questions in a separate app test. That is not a model score.

[Full results](docs/evaluation.md) · [Synthetic dataset update](docs/datasets/tutar-chat-v5/README.md)

The dataset update publishes **317 synthetic examples** from a **600-conversation local training candidate**. No new model was trained on it.

## Run locally

[Setup, architecture and model links](docs/studio-guide.md) · [Text-only browser demo (2.5 GB first download)](https://biontra.github.io/tutar-browser.html)

The original application code and tests are [MIT-licensed](LICENSE). Data, model weights and demo media are excluded.
