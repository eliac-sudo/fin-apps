# Letteratura statistica per il revisore

57 lavori, ognuno controllato su OpenAlex, Crossref o arXiv (titolo, autori, anno, rivista, DOI). 23 letti nel testo completo; gli altri solo nell'abstract o nella scheda, perché il testo è a pagamento o il sito blocca i programmi (SSRN, NBER, Wiley): per quelli non citiamo frasi. Le citazioni qui sotto sono controllate parola per parola sul testo con `python -m bzd.revisore_lit check`. I testi stanno in `data/literature/revisore/`, fuori dal repository.

Il progetto del revisore che ne esce è in [PROGETTO.md](PROGETTO.md).

## Test multipli e data snooping

- White (2000), *A Reality Check for Data Snooping*, Econometrica. https://doi.org/10.1111/1468-0262.00152. Letto: abstract.
- Hansen (2005), *A Test for Superior Predictive Ability*, Journal of Business and Economic Statistics. https://doi.org/10.1198/073500105000000063. Letto: abstract.
- Romano, Wolf (2005), *Stepwise Multiple Testing as Formalized Data Snooping*, Econometrica. https://doi.org/10.1111/j.1468-0262.2005.00615.x. Letto: abstract.
- Hansen, Lunde, Nason (2011), *The Model Confidence Set*, Econometrica. https://doi.org/10.3982/ecta5771. Letto: testo completo.
  - «A MCS is a set of models that is constructed such that it will contain the best model with a given level of confidence.» → Insieme dei modelli migliori, per scegliere tra varianti senza illudersi.
- Sullivan, Timmermann, White (1999), *Data‐Snooping, Technical Trading Rule Performance, and the Bootstrap*, The Journal of Finance. https://doi.org/10.1111/0022-1082.00163. Letto: abstract.
- Lo, MacKinlay (1990), *Data-Snooping Biases in Tests of Financial Asset Pricing Models*, Review of Financial Studies. https://doi.org/10.1093/rfs/3.3.431. Letto: abstract.
- Harvey, Liu, Zhu (2015), *… and the Cross-Section of Expected Returns*, Review of Financial Studies. https://doi.org/10.1093/rfs/hhv059. Letto: testo completo.
  - «A new factor needs to clear a much higher hurdle, with a t-statistic greater than 3.0.» → Soglia t > 3 per ogni risultato che dichiariamo «regge».
  - «We choose to set αw at 5% (Holm, FWER) and αd at 1% (BHY, FDR) for our main results.» → Correzione su tutto il programma: Holm al 5% e Benjamini-Hochberg-Yekutieli all'1%, riportate tutte e due.
- Harvey, Liu (2014), *Evaluating Trading Strategies*, The Journal of Portfolio Management. https://doi.org/10.3905/jpm.2014.40.5.108. Letto: testo completo.
- Harvey, Liu (2015), *Backtesting*, The Journal of Portfolio Management. https://doi.org/10.3905/jpm.2015.42.1.013. Letto: testo completo.
  - «The 50% haircut is only a rule of thumb. Our article’s goal is to develop an analytical way to determine the haircut’s magnitude.» → Lo «sconto» sullo Sharpe va calcolato dal numero di prove, non fissato a occhio.
- Harvey (2017), *Presidential Address: The Scientific Outlook in Financial Economics*, The Journal of Finance. https://doi.org/10.1111/jofi.12530. Letto: testo completo.
  - «If a test is based on a normal approximation and the z-score is given by Z, then the MBF is simply exp(–Z2/2)» → Fattore di Bayes minimo, da riportare accanto al p-value.
  - «SD-MBF = –exp(1) × p-value × ln(p-value)» → Seconda versione del fattore di Bayes minimo, dal solo p-value.
  - «The threshold depends on the economic plausibility of the hypothesis.» → Le probabilità a priori vanno scritte prima, per ogni ipotesi: più l'idea è strana, più alta la soglia.
- Harvey, LIU (2020), *False (and Missed) Discoveries in Financial Economics*, The Journal of Finance. https://doi.org/10.1111/jofi.12951. Letto: testo completo.
- Harvey, Liu (2021), *Lucky factors*, Journal of Financial Economics. https://doi.org/10.1016/j.jfineco.2021.04.014. Letto: solo scheda.
- Holm (1979), *A Simple Sequentially Rejective Multiple Test Procedure*, Scandinavian Journal of Statistics. https://openalex.org/W2121044470. Letto: abstract.
- Benjamini, Hochberg (1995), *Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing*, Journal of the Royal Statistical Society Series B (Statistical Methodology). https://doi.org/10.1111/j.2517-6161.1995.tb02031.x. Letto: abstract.
- Benjamini, Yekutieli (2001), *The control of the false discovery rate in multiple testing under dependency*, The Annals of Statistics. https://doi.org/10.1214/aos/1013699998. Letto: abstract.
- Novy‐Marx (2015), *Backtesting Strategies Based on Multiple Signals*, National Bureau of Economic Research. https://doi.org/10.3386/w21329. Letto: abstract.
## Sharpe e overfitting dei backtest

- Bailey, Prado (2012), *The Sharpe ratio efficient frontier*, The Journal of Risk. https://doi.org/10.21314/jor.2012.255. Letto: testo completo.
  - «self.PSR=norm.cdf((sr-self.sr_ref)*(self.obs-1)**0.5/» → Sharpe probabilistico, dal codice degli autori; rifatto il loro esempio (PSR 0,95, MinTRL 59,895 mesi).
  - «or approx. 4.99 years» → Valore di controllo del track record minimo.
- Bailey, Prado (2014), *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality*, The Journal of Portfolio Management. https://doi.org/10.3905/jpm.2014.40.5.094. Letto: testo completo.
  - «Essentially, DSR is a PSR where the rejection threshold is adjusted to reflect the multiplicity of trials.» → Sharpe deflazionato: la soglia sale con il numero di prove del programma.
  - «maxZ=(1-emc)*ss.norm.ppf(1-1./numTrials)+emc*ss.norm.ppf(1-1./(numTrials*np.e))» → Formula del massimo atteso, dal codice degli autori; il nostro calcolo rifà il loro esempio (0,9004 con 100 prove, 0,95 con 46).
  - «The investor has recognized that there is only a 90% chance that the true SR associated with this strategy is greater than zero.» → Valore di controllo per i test automatici.
- Bailey, Borwein, Prado e altri (2014), *Pseudo-Mathematics and Financial Charlatanism: The Effects of Backtest Overfitting on Out-of-Sample Performance*, Notices of the American Mathematical Society. https://doi.org/10.1090/noti1105. Letto: abstract.
- Bailey, Borwein, Prado e altri (2016), *The probability of backtest overfitting*, The Journal of Computational Finance. https://doi.org/10.21314/jcf.2016.322. Letto: testo completo.
  - «First, we form a matrix M by collecting the performance series from the N trials.» → Probabilità di overfitting (CSCV): serve la serie di ogni variante provata, non solo della migliore.
  - «For instance, if S = 16, we will form 12, 780 combinations.» → Attenzione: C(16,8) fa 12.870, non 12.780; un refuso nell'articolo, trovato rifacendo il conto. Il codice usa il calcolo, non il numero stampato.
- Lo (2002), *The Statistics of Sharpe Ratios*, Financial Analysts Journal. https://doi.org/10.2469/faj.v58.n4.2453. Letto: abstract.
- Ledoit, Wolf (2008), *Robust performance hypothesis testing with the Sharpe ratio*, Journal of Empirical Finance. https://doi.org/10.1016/j.jempfin.2008.03.002. Letto: testo completo.
  - «we suggest to construct a studentized time series bootstrap confidence interval for the difference of the Sharpe ratios» → Per confrontare due Sharpe: bootstrap a blocchi studentizzato, non il test classico.
- Arnott, Harvey, Markowitz (2019), *A Backtesting Protocol in the Era of Machine Learning*, The Journal of Financial Data Science. https://doi.org/10.3905/jfds.2019.1.064. Letto: testo completo.
  - «Given 20 randomly selected strategies, one strategy will likely exceed the two-sigma threshold (t-statistic of 2.0 or above) purely by chance.» → Contare tutte le prove fatte, anche quelle scartate.
  - «Any suspicion that the hypothesis was developed after looking at the data is an obvious red flag.» → Controllo: la pre-registrazione dice cosa era già stato visto?
  - «The sample should never change after the research begins.» → Controllo: periodo e mercati sono quelli scritti prima?
  - «the only true out of sample is the live trading experience» → Il verdetto vero resta la prova sui dati futuri.
  - «Recognize That Iterated Out of Sample Is Not Out of Sample» → Una regola ritoccata dopo un fallimento è un test nuovo, non una conferma.
- Prado (2018), *The 10 Reasons Most Machine Learning Funds Fail*, The Journal of Portfolio Management. https://doi.org/10.3905/jpm.2018.44.6.120. Letto: abstract.
## Dipendenza, bootstrap, finestre sovrapposte

- Efron (1979), *Bootstrap Methods: Another Look at the Jackknife*, The Annals of Statistics. https://doi.org/10.1214/aos/1176344552. Letto: abstract.
- Künsch (1989), *The Jackknife and the Bootstrap for General Stationary Observations*, The Annals of Statistics. https://doi.org/10.1214/aos/1176347265. Letto: abstract.
- Politis, Romano (1994), *The Stationary Bootstrap*, Journal of the American Statistical Association. https://doi.org/10.1080/01621459.1994.10476870. Letto: abstract.
- Politis, White (2004), *Automatic Block-Length Selection for the Dependent Bootstrap*, Econometric Reviews. https://doi.org/10.1081/etc-120028836. Letto: abstract.
- Newey, West (1987), *A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix*, Econometrica. https://doi.org/10.2307/1913610. Letto: abstract.
- Hodrick (1992), *Dividend Yields and Expected Stock Returns: Alternative Procedures for Inference and Measurement*, Review of Financial Studies. https://doi.org/10.1093/rfs/5.3.351. Letto: abstract.
- Valkanov (2003), *Long-horizon regressions: theoretical results and applications*, Journal of Financial Economics. https://doi.org/10.1016/s0304-405x(03)00065-5. Letto: solo scheda.
## Studi di evento

- Brown, Warner (1985), *Using daily stock returns*, Journal of Financial Economics. https://doi.org/10.1016/0304-405x(85)90042-x. Letto: solo scheda.
- MacKinlay (1997), *Event Studies in Economics and Finance*, Journal of Economic Literature. https://openalex.org/W2130162792. Letto: abstract.
- Kolari, Pynnönen (2010), *Event Study Testing with Cross-sectional Correlation of Abnormal Returns*, Review of Financial Studies. https://doi.org/10.1093/rfs/hhq072. Letto: abstract.
## Repliche e calo dopo la pubblicazione

- McLean, Pontiff (2016), *Does Academic Research Destroy Stock Return Predictability?*, The Journal of Finance. https://doi.org/10.1111/jofi.12365. Letto: abstract.
- Hou, Chen, Zhang (2018), *Replicating Anomalies*, Review of Financial Studies. https://doi.org/10.1093/rfs/hhy131. Letto: abstract.
- Chen, Zimmermann (2021), *Open Source Cross-Sectional Asset Pricing*, Critical Finance Review. https://doi.org/10.1561/104.00000112. Letto: abstract.
- Jensen, Kelly, Pedersen (2023), *Is There a Replication Crisis in Finance?*, The Journal of Finance. https://doi.org/10.1111/jofi.13249. Letto: abstract.
## p-value, pre-registrazione, falsi positivi

- Ioannidis (2005), *Why Most Published Research Findings Are False*, PLoS Medicine. https://doi.org/10.1371/journal.pmed.0020124. Letto: testo completo.
  - «Corollary 4: The greater the flexibility in designs, definitions, outcomes, and analytical modes in a scientific field, the less likely the research findings are to be true.» → Più scelte libere, meno credibile il risultato: per questo congeliamo le regole.
- Simmons, Nelson, Simonsohn (2011), *False-Positive Psychology: Undisclosed Flexibility in Data Collection and Analysis Allows Presenting Anything as Significant*, Psychological Science. https://doi.org/10.1177/0956797611417632. Letto: abstract.
- Gelman, Loken (2014), *The Statistical Crisis in Science*, American Scientist. https://doi.org/10.1511/2014.111.460. Letto: solo scheda.
- Wasserstein, Lazar (2016), *The ASA Statement on p -Values: Context, Process, and Purpose*, The American Statistician. https://doi.org/10.1080/00031305.2016.1154108. Letto: testo completo.
  - «P-values do not measure the probability that the studied hypothesis is true, or the probability that the data were produced by random chance alone.» → Nell'app non scrivere mai «probabilità che sia vero» accanto a un p-value.
- Benjamin, Berger, Johannesson e altri (2017), *Redefine statistical significance*, Nature Human Behaviour. https://doi.org/10.1038/s41562-017-0189-z. Letto: solo scheda.
- Nosek, Ebersole, DeHaven e altri (2018), *The preregistration revolution*, Proceedings of the National Academy of Sciences. https://doi.org/10.1073/pnas.1708274114. Letto: testo completo.
  - «Mistaking generation of postdictions with testing of predictions reduces the credibility of research findings.» → Separare sempre storico esplorativo e prova sui dati futuri.
## Test sequenziali e confronto di previsioni

- O’Brien, Fleming (1979), *A Multiple Testing Procedure for Clinical Trials*, Biometrics. https://doi.org/10.2307/2530245. Letto: abstract.
- Lan, DeMets (1983), *Discrete Sequential Boundaries for Clinical Trials*, Biometrika. https://doi.org/10.1093/biomet/70.3.659. Letto: abstract.
- Diebold, Mariano (1995), *Comparing Predictive Accuracy*, Journal of Business and Economic Statistics. https://doi.org/10.1080/07350015.1995.10524599. Letto: abstract.
## Controlli automatici e revisori con modelli linguistici

- Nuijten, Hartgerink, Assen e altri (2015), *The prevalence of statistical reporting errors in psychology (1985–2013)*, Behavior Research Methods. https://doi.org/10.3758/s13428-015-0664-2. Letto: testo completo.
  - «half of all published psychology papers that use NHST contained at least one p-value that was inconsistent with its test statistic and degrees of freedom» → Ricalcolare ogni p-value dai suoi numeri (come statcheck).
- Brown, Heathers (2016), *The GRIM Test: A Simple Technique Detects Numerous Anomalies in the Reporting of Results in Psychology*, Social Psychological and Personality Science. https://doi.org/10.1177/1948550616673876. Letto: abstract.
- Liu, Shah (2023), *ReviewerGPT? An Exploratory Study on Using Large Language Models for Paper Reviewing*, arXiv. https://doi.org/10.48550/arxiv.2306.00622. Letto: testo completo.
  - «prompting with a specific question (e.g., to identify errors) outper- forms prompting to simply write a review» → L'agente risponde a domande precise, non scrive una recensione libera.
  - «across 119 {checklist question, paper} pairs, the LLM had an 86.6% accuracy» → Le liste di controllo chiuse funzionano discretamente.
  - «committing errors in its evaluations for 6 out of the 10 pairs» → I giudizi d'insieme no: il verdetto lo decide il codice.
- Liang, Zhang, Cao e altri (2024), *Can Large Language Models Provide Useful Feedback on Research Papers? A Large-Scale Empirical Analysis*, NEJM AI. https://doi.org/10.1056/aioa2400196. Letto: testo completo.
  - «average overlap 30.85% for Nature journals, 39.23% for ICLR» → Un modello coglie circa un terzo dei punti di un revisore umano: utile, non sostitutivo.
- D’Arcy, Hope, Birnbaum e altri (2024), *MARG: Multi-Agent Review Generation for Scientific Papers*, arXiv. https://doi.org/10.48550/arxiv.2401.04259. Letto: testo completo.
  - «reducing the rate of generic comments from 60% to 29%» → Senza domande mirate i commenti sono spesso generici.
- Lu, Lu, Lange e altri (2024), *The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery*, arXiv. https://doi.org/10.48550/arxiv.2408.06292. Letto: testo completo.
  - «achieves 70% accuracy when combining 5 rounds of self-reflection, 5 ensembled reviews, and a 1-shot review example» → Ripetere e far rileggere aiuta poco e costa: lo usiamo solo per verificare le obiezioni.
- Walters, Wilder (2023), *Fabrication and errors in the bibliographic citations generated by ChatGPT*, Scientific Reports. https://doi.org/10.1038/s41598-023-41032-5. Letto: testo completo.
  - «55% of the GPT-3.5 citations but just 18% of the GPT-4 citations are fabricated» → Le citazioni a memoria sono inaffidabili: l'agente cita solo testi che gli diamo.
- Dhuliawala, Komeili, Xu e altri (2024), *Chain-of-Verification Reduces Hallucination in Large Language Models*, Findings of the Association for Computational Linguistics: ACL (Findings of ACL). https://doi.org/10.18653/v1/2024.findings-acl.212. Letto: testo completo.
  - «(iii) answers those questions independently so the answers are not biased by other responses» → Ogni obiezione si riverifica con una domanda separata, senza la bozza.
- Guan, Chen, Meng e altri (2026), *FinVerify: A Verification Framework for Financial Agents*, arXiv (preprint, 2026-11-16). https://arxiv.org/abs/2611.20423. Letto: testo completo.
  - «an evidence-bound LLM structures the inputs, and determin- istic validators check the applicable requirements» → Il modello propone, il codice certifica.
  - «FinVerify returns Reject when a violation is established and Ab- stain when required evidence is insufficient» → Tre esiti per ogni controllo: ok, problema, non verificabile.
  - «increases accepted-claim precision from the LLM judge’s 56.4% to 76.7%, with 81.2% coverage» → Il controllo nel codice alza la precisione.
- Gong, Luo, Yu e altri (2026), *LLM-Generated Investment Research Memos Need Validation*, arXiv (preprint, 2026-11-03). https://arxiv.org/abs/2611.04375. Letto: testo completo.
  - «only 1.17–1.77% of claims are refuted, yet 36.94–41.11% of memos contain at least one refuted claim» → Un errore raro per frase diventa frequente per documento: si controlla ogni numero.
