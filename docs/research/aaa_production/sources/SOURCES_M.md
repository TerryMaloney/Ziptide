# Sources M: Research 9, AI production

Prefix M. Every entry was opened in this session unless marked "search-confirmed" or "abstract only".

## Image quality and visual regression

**M1. Zhou Wang, Alan C. Bovik, Hamid R. Sheikh, Eero P. Simoncelli, "Image quality assessment: from error visibility to structural similarity" (IEEE Transactions on Image Processing 13(4), 2004) [STUDY, abstract only]**
URL: https://pubmed.ncbi.nlm.nih.gov/15376593/
- Introduces SSIM: measures loss of structural information rather than visible error; validated against subjective ratings of JPEG and JPEG2000 images.

**M2. Richard Zhang, Phillip Isola, Alexei Efros, Eli Shechtman, Oliver Wang, "The Unreasonable Effectiveness of Deep Features as a Perceptual Metric" (CVPR 2018) [STUDY, abstract only]**
URL: https://arxiv.org/abs/1801.03924
- New dataset of human similarity judgements; deep-network features (LPIPS) beat PSNR and SSIM "by a wide margin" across architectures.

**M3. NVIDIA Research (Andersson et al.), "FLIP: A Difference Evaluator for Alternating Images" (HPG 2020, NVIDIA) [STUDY]**
URL: https://research.nvidia.com/sites/default/files/node/3260/FLIP_Paper.pdf
- Colour pipeline (contrast-sensitivity filtering, CIELAB, HyAB) plus a feature pipeline for edges and points; per-pixel error in [0,1]; depends on pixels per degree, default 67 PPD (0.69 m-wide 4K monitor at 0.70 m). Stated limits: no masking model, not designed for HDR input.

**M4. NVIDIA Developer Blog, "FLIP: A Difference Evaluator for Alternating Images" [FACT-DOC]**
URL: https://developer.nvidia.com/blog/flip-a-difference-evaluator-for-alternating-images
- FLIP approximates what a viewer sees when flipping between two images; accounts for viewing distance and pixel size; its error maps matched perceived errors better than SSIM and LPIPS in a user study; code published in C++, MATLAB, NumPy/SciPy and PyTorch.

**M5. Unity, "About the Graphics Test Framework" (com.unity.testframework.graphics 8.9.1-exp.1) [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.testframework.graphics@8.9/manual/index.html
- Renders and compares against reference images stored by ColorSpace/Platform/GraphicsAPI with a shared fallback folder; `ImageAssert.AreEqual`; Android loads reference bundles asynchronously in `UnitySetUp`; XR configurations can be filtered. Version string carries "exp".

**M6. Unity, "Class ImageComparisonSettings" (Graphics Tests Framework 8.5) [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.testframework.graphics@8.5/api/UnityEngine.TestTools.Graphics.ImageComparisonSettings.html
- Fields include `PerPixelCorrectnessThreshold` (deltaE), `AverageCorrectnessThreshold`, `IncorrectPixelsThreshold`, `RMSEThreshold`, `TargetWidth/Height`, `TargetMSAASamples`, `UseBackBuffer`, `UseHDR`.

**M7. Epic Games, "Screenshot Comparison Tool in Unreal Engine" [FACT-DOC]**
URL: https://dev.epicgames.com/documentation/unreal-engine/screenshot-comparison-tool-in-unreal-engine
- Ground truth per Platform_RHI_ShaderModel with "Add As Alternative"; tolerance presets (default Low because TAA adds per-pixel variation); global and local error limits; ignore-anti-aliasing and luminance-only modes; disabling noisy features; approval through source control.

**M8. Bart Wronski, "How (not) to test graphics algorithms" (2019) [DEV]**
URL: https://bartwronski.com/2019/08/14/how-not-to-test-graphics-algorithms/
- Exact-match golden tests blocked a team on pixel noise; float results vary with platform, flags and driver; prefer synthetic unit tests with programmatic checks; keep only "no more than 10-15!" end-to-end golden smoke tests.

**M9. Meta, "Capture screenshots and videos with Meta Quest Developer Hub" [FACT-DOC]**
URL: https://developers.meta.com/horizon/documentation/unity/ts-odh-media
- MQDH screenshot as single eye (default) or both eyes; MP4 recordings up to three minutes; cast "Original (1:1)" is the uncropped compositor image, roughly square per eye.

**M10. Android Developers, "Android Debug Bridge (adb)" [FACT-DOC]**
URL: https://developer.android.com/tools/adb
- `adb exec-out screencap -p > screen.png`; `screenrecord` default and maximum time limit 180 s, no audio, default 20 Mbps.

## Gameplay agents and automated testing

**M11. Joakim Bergdahl, Camilo Gordillo, Konrad Tollmar, Linus Gisslén (EA SEED), "Augmenting Automated Game Testing with Deep Reinforcement Learning" (IEEE CoG 2020) [STUDY]**
URL: https://arxiv.org/pdf/2103.15819
- RL agent walked through a wall missing its collision mesh that a navmesh bot never found; timeout positions revealed all five stuck traps; RL is a complement to scripted tests ("Not all problems are better solved with RL"); training cost 50 to 1000 million frames.

**M12. Camilo Gordillo, Joakim Bergdahl, Konrad Tollmar, Linus Gisslén (EA SEED), "Improving Playtesting Coverage via Curiosity Driven Reinforcement Learning Agents" (IEEE CoG 2021) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2103.13798v2
- Agents rewarded for novelty cover a complex 3D map; the coverage data plus visualisations help spot issues and guide design.

**M13. Ubisoft La Forge, "Deep Reinforcement Learning for Navigation in AAA Video Games" (arXiv 2011.04764; listed in IJCAI 2021 proceedings, search-confirmed) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2011.04764
- Navmesh graphs become intractable with grapples, jetpacks and double jumps; the RL agent reached at least 90% success on large Unity maps, one modelled on a Ubisoft game.

**M14. ComputerWeekly, "How TensorFlow makes Candy Crush virtual players" (King; Alex Nodet, Philipp Eisen) [PRESS reporting DEV]**
URL: https://www.computerweekly.com/news/252456896/How-TensorFlow-makes-Candy-Crush-virtual-players
- A supervised player model (about 20 iterations) predicts level difficulty; feedback on a new level in about five minutes vs about a week of human testers playing each level 20 times.

**M15. Game Developer, "Sea of Thieves devs share automated testing tips at GDC 2019" (Robert Masella, Rare) [DEV, preview only]**
URL: https://gamedeveloper.com/production/-i-sea-of-thieves-i-devs-share-automated-testing-tips-at-gdc-2019
- Preview of the talk: Rare built a framework so the whole team could write automated gameplay tests; covers test types and reliable tests on a live game. No figures in the preview.

**M16. Unity Technologies (arXiv 1809.02627), "Unity: A General Platform for Intelligent Agents" (arXiv 1809.02627, 2018) [STUDY, abstract only]**
URL: https://arxiv.org/abs/1809.02627v2
- Presents Unity and the ML-Agents Toolkit as a general simulation platform for agent research.

**M17. Unity, "XR Interaction Simulator overview" (XR Interaction Toolkit 3.1) [FACT-DOC]**
URL: https://docs.unity3d.com/Packages/com.unity.xr.interaction.toolkit@3.1/manual/xr-interaction-simulator-overview.html
- Sample that turns keyboard, mouse or gamepad input into simulated headset, controller or hand input; "primarily designed as an Editor-only testing tool"; works through simulated input, not by moving the rig directly.

**M18. Carlos García Ling, Konrad Tollmar, Linus Gisslén (KTH, EA SEED), "Using Deep Convolutional Neural Networks to Detect Rendered Glitches in Video Games" (AIIDE 2020) [STUDY, abstract only]**
URL: https://ojs.aaai.org/index.php/AIIDE/article/view/7409
- Detects stretched, low-resolution, missing and placeholder textures: 86.8% accuracy, 88% detection, 8.7% false positives, trained on generated data.

## VR ergonomics

**M19. Meta, "Comfort and usability" design guidelines [FACT-DOC]**
URL: https://developers.meta.com/horizon/design/comfort/
- Qualitative: avoid extended direct interaction with far objects; direct-touch items should not be too close to the eyes; repetitive motions tire users; support standing, seated and assistive-device users. No numeric distances.

**M20. Meta, "Hands best practices" [FACT-DOC]**
URL: https://developers.meta.com/horizon/design/hands-best-practices/
- Keep hands relaxed at chest level; avoid holding hands above heart level or excessive reaching; no gestures closer than 10 cm to the headset; include rest periods.

**M21. Juan David Hincapié-Ramos, Xiang Guo, Paymahn Moghadasian, Pourang Irani, "Consumed Endurance: A Metric to Quantify Arm Fatigue of Mid-Air Interactions" (CHI 2014) [STUDY, abstract only]**
URL: https://hci.cs.umanitoba.ca/Publications/details/consumed-endurance-a-metric-to-quantify-arm-fatigue-of-mid-air-interactions
- A biomechanical arm-fatigue metric computed from tracked skeleton poses; correlates strongly with Borg CR10 perceived exertion; workbench published.

## Provenance

**M22. Content Authenticity Initiative open-source docs, "Writing assertions and actions" [FACT-DOC]**
URL: https://opensource.contentauthenticity.org/docs/manifest/writing/assertions-actions
- `c2pa.actions` / `c2pa.actions.v2` with `action` (e.g. `c2pa.created`), `digitalSourceType` (IPTC `trainedAlgorithmicMedia`, `compositeWithTrainedAlgorithmicMedia`), `softwareAgent` object, `parameters`.

**M23. C2PA, "Use of Content Credentials to Identify Synthetic and Non-Synthetic Content" (2026) [FACT-DOC]**
URL: https://c2pa.org/wp-content/uploads/sites/33/2026/07/Use-of-Content-Credentials-to-Identify-Synthetic-and-Non-Synthetic-Content.pdf
- `humanEdits` source type for human edits to AI output; `c2pa.ai-disclosure` assertion; prompts and references as `inputTo` ingredients (warns they may hold sensitive data); audio temporal regions; detached sidecar manifests where a format cannot embed one. Informative, not normative.

**M24. PC Gamer, "Steam updates AI disclosure form…" (January 2026) [PRESS reporting platform policy]**
URL: https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/
- Steam distinguishes pre-generated and live-generated AI content; disclosure covers content that ships and is consumed by players, not behind-the-scenes efficiency tools.

## Style similarity and model judges

**M25. Alec Radford et al., "Learning Transferable Visual Models From Natural Language Supervision" (CLIP, ICML 2021 / PMLR v139) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2103.00020
- Trained on 400 million image-text pairs; zero-shot transfer competitive with supervised baselines.

**M26. arXiv 2404.01292, "Measuring Style Similarity in Diffusion Models" (ECCV 2024, search-confirmed venue) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2404.01292v1
- Builds a style dataset and extracts style descriptors for style retrieval and attribution, motivated by existing tools retrieving images with similar content rather than similar style.

**M27. arXiv 2306.05685, "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (NeurIPS 2023) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2306.05685
- Strong judges reach over 80% agreement with human preferences; documented position, verbosity and self-enhancement biases and limited reasoning.

**M28. Chen et al., "MLLM-as-a-Judge: Assessing Multimodal LLM-as-a-Judge with Vision-Language Benchmark" (ICML 2024) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2402.04788
- Multimodal judges agree with humans on pair comparison but diverge on scoring and batch ranking; biases, hallucinated content and inconsistency even in GPT-4V.

**M29. Pooyan Rahmanzadehgervi et al., "Vision language models are blind" (ACCV 2024) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2407.06581v4
- Seven trivially easy visual tasks (overlapping circles, line crossings): four VLMs averaged 58.07%, best 77.84%; failures concentrate where shapes overlap or sit close together.

## Multi-agent and human-in-the-loop

**M30. arXiv 2307.07924, "ChatDev: Communicative Agents for Software Development" (arXiv) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2307.07924v5
- Role-specialised agents for design, coding and testing; a chat chain guides what they discuss and "communicative dehallucination" how.

**M31. arXiv 2308.00352, "MetaGPT: Meta Programming for a Multi-Agent Collaborative Framework" (arXiv) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2308.00352v5
- Encodes standard operating procedures into prompt sequences; role assembly line; verification of intermediate results to stop cascading hallucinations.

**M32. arXiv 2503.13657, "Why Do Multi-Agent LLM Systems Fail?" (arXiv) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2503.13657v3
- MAST taxonomy: 14 failure modes in three groups (system design, inter-agent misalignment, task verification), from 1,600+ traces of 7 frameworks; expert kappa 0.88.

**M33. arXiv 2310.06770, "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?" (ICLR 2024) [STUDY, abstract only]**
URL: https://arxiv.org/abs/2310.06770
- 2,294 real issues from 12 Python repositories; the best model at publication resolved about 1.96%. Cited only to show that benchmark-era agent capability changes fast and must be re-measured, not assumed.

**M34. Microsoft Research blog, "Guidelines for human-AI interaction design" (CHI 2019 guidelines) [STUDY/DEV]**
URL: https://www.microsoft.com/en-us/research/blog/guidelines-for-human-ai-interaction-design/
- 18 guidelines condensed from 150+ recommendations, including: make clear how often the system may be wrong (G2), support efficient correction (G9), scope services when in doubt (G10), make clear why the system did what it did (G11).
