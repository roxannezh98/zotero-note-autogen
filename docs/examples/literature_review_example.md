# Literature Review Example

## Semantic Context For Speech Recognition

Recent work shows a recurring pattern: speech recognition can benefit from language-level or semantic constraints that operate after or alongside acoustic decoding. Earlier semantic-language-model work argued that semantic analysis can complement word and class language models when improving recognition accuracy (Erdogan et al., 2005). Later N-best rescoring approaches made this idea more practical for black-box ASR systems by using domain language models and semantic parsers to reorder candidate transcripts (Corona et al., 2017).

## Transformer-Based Rescoring

Transformer language models extend this direction by modeling longer-range contextual consistency in ASR hypotheses. BERT-based rescoring uses semantic representations of N-best candidates to select transcripts with lower word error rates, especially when acoustic evidence is ambiguous or noisy (Fohr & Illina, 2021). This suggests that semantic plausibility can be treated as a post-decoding signal rather than only as a component inside the original ASR system.

## Relevance To Research Workflows

For a speech recognition collection, these papers form a clear theme: recognition quality is not only an acoustic modeling problem, but also a semantic selection problem. A Zotero-driven review workflow can make this theme easier to track by keeping each paper connected to structured notes and reusable in-text citations (Corona et al., 2017; Fohr & Illina, 2021).

## References

- Corona, R.; Thomason, J.; Mooney, R. (2017). Improving black-box speech recognition using semantic parsing. Proceedings of the Eighth International Joint Conference on Natural Language Processing.
- Erdogan, H.; Sarikaya, R.; Chen, S. F.; Gao, Y.; Picheny, M. (2005). Using semantic analysis to improve speech recognition performance. Computer Speech & Language.
- Fohr, D.; Illina, I. (2021). BERT-based semantic model for rescoring N-best speech recognition list. Proceedings of INTERSPEECH 2021.
