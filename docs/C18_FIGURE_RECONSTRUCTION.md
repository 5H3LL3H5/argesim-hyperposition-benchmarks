# C18 data modes: public teaching data and local research data

The public v12 teaching variant uses `C18-SYNTHETIC-v1` exclusively. It is not
an ARGESIM C18 experimental reproduction and does not change catalog status
`specified`. No published vector ordinate or historical fitted coefficient is
used to generate these data. Both sequences have 2000 samples at 100 Hz,
0.00 to 19.99 s, dimensionless values, zero initial output and independent
excitation seeds 173 and 941. Fixed-point generator source is
`argesim_benchmarks/models/c18_synthetic.py` (integer scale 1000000).

The canonical combined synthetic CSV SHA-256 is
`c6c65761b0261141d7dc439b14bd68df928229430b607c52dacc412494a65d17`.
The two shipped copies must equal the generator byte for byte. Run:

```sh
python -m argesim_benchmarks run C18 all --kwargs-json '{"use_synthetic":true,"epochs":2}'
python -m argesim_benchmarks run C18 all --kwargs-json '{"training":"/private/train.csv","validation":"/private/test.csv"}'
```

External pairs require `time_s,thickening,force`, finite numeric data and the
uniform 100 Hz grid. Optional `training_sha256` and `validation_sha256` pin
file bytes. File hashes are not proof of authenticity or permission. Keep
external inputs and outputs outside all package roots and publication staging.
A local historical combined reconstruction can be selected explicitly via
`use_digitized=true` and `digitized_path=/private/...`. The reconstructed
CSV hash is `36ca0ab924cb98d34cd285a2147b358cc941452c6c5c7fafbeb7ae6dd1c75a42`.
It is not shipped. The source PDF hash is
`af31e3a2c385d498529c89482f20764b8629f42e353b25a7017f0bd3d7507886`.

Historical source: A. Belic, Identification of Nonlinear Dynamics - Neural
Networks versus Transfer Functions, Simulation News Europe 15(43), 2005,
pp. 23-24, Figs. 1-2. The definition acknowledges B. Simunic for measurement
provision. [Definition](https://www.sne-journal.org/fileadmin/user_upload_sne/benchmarks/C18/C18-definition.pdf).
Original 100 Hz recordings and object-specific redistribution clearance:
NOT VERIFIED (rights inquiry sent 2026-12-12). The historical digitized results
remain historical observations, not synthetic regression targets. Published
reference correlations and local reconstruction scores must not be used as
acceptance thresholds on new synthetic data. Original-data validation remains
open until provenance, rights and independent reproduction are established.
