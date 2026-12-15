# How to review a worked example in the solver study

This companion to the [writing standard](source-transfer.md#editorial-standard-133)
is for authors and reviewers of the three volumes. Its six comparisons
use the [PR base](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/tree/fd16647b3a08f2453e329d3e4bba21eb95228bbb)
and the chapter files beside this guide. Row numbers count data rows of
the [section inventory](section-inventory.csv) from one. That file gives
both line ranges and both SHA-256 values. The wording below is an editorial
demonstration in English. The controls marked "Try" are new exercises for
reviewers. They are separate from reported runs and from the German prose.

## Start with a question a reader can answer

For a case study, name the system and ask which output would distinguish
two explanations. A prediction can help when either answer seems plausible.
Let the reader inspect a figure, define its symbols and units, derive the
relation, then work one small case. State the algorithm, vary one condition
and say where the conclusion stops. For instance, if two errors differ,
first ask whether the grid changed, the output time changed or both did.

For a proof, begin with a claim and its hypotheses. A drawing can expose
a missing assumption. Follow the derivation with a boundary case that
would invalidate one step. For an implementation, trace the mathematical
state through one operation before showing array offsets or API calls.
Finish with an executable input that tests a failure path. For a lab,
give a command, a version, an input and the observable that would refute
the claim. Preserve the actual outcome even when the experiment fails.

Two distinct [editorial samples](additional-pdf-transfer.md) informed this
sequence. The Dortmund sample suggests keeping output errors and degrees
of freedom separate. The heat example separates a physical constraint,
a learned map and the use of an estimate to start a solver. Both samples
have their own [edition hashes](source-transfer.md). Their observations
do not establish rights to reproduce figures from other editions.

## What supports these choices

On 15 December 2026 we checked the ten article records below
against the DOI registrations in Crossref, including author order,
journal, year, volume, issue and pages or article number. The linked
sources describe the evidence. The teaching choices and examples here
are proposals. We have no measurements of student learning from this book.

| Source and scope | Application and limit |
| --- | --- |
| [Sweller, Cognitive Science 12(2), 257-285, 1988](https://doi.org/10.1207/s15516709cog1202_4) analyses the cost of searching for a solution while learning its structure. | Derive the Fourier scale once before carrying it through a recursion. This is a design rationale. It supplies no limit on the number of symbols on a page. |
| [Sweller and Cooper, Cognition and Instruction 2(1), 59-89, 1985](https://doi.org/10.1207/s1532690xci0201_3) tested worked algebra examples. Subsequent gains depended on similarity of problem structure. | Change one input after the worked case, then ask a separate transfer question. A repeated calculation alone gives little evidence of transfer to a coupled solver. |
| [Atkinson, Derry, Renkl and Wortham, Review of Educational Research 70(2), 181-214, 2000](https://doi.org/10.3102/00346543070002181) review example design and self-explanation during skill acquisition. | Let readers explain why a constraint is active before solving the adjacent problem. More experienced readers can start with the counterexample. |
| [Prince and Felder, Journal of Engineering Education 95(2), 123-138, 2006](https://doi.org/10.1002/j.2168-9830.2006.tb00884.x) compare inductive approaches in engineering. The evidence differs by method. | Start the transport example at a corner where two boundaries meet. This adapts a teaching method to print. A chapter cannot supply the interaction of a class. |
| [Crouch, Fagen, Callan and Mazur, American Journal of Physics 72(6), 835-838, 2004](https://doi.org/10.1119/1.1707018) studied prediction before a classroom demonstration. | When useful, invite a prediction such as the sign of a control move. A reader can also go straight to the calculation. The experiment concerned live demonstrations. |
| [Freeman et al., PNAS 111(23), 8410-8415, 2014](https://doi.org/10.1073/pnas.1319030111) synthesise 225 comparisons of undergraduate STEM instruction. | Give the reader an operation to perform and a result to check. The interventions varied. Their pooled effects do not estimate the effect of this page design. |
| [Mayer and Moreno, Educational Psychologist 38(1), 43-52, 2003](https://doi.org/10.1207/s15326985ep3801_6) discuss how coordinating words with images can reduce avoidable work in multimedia lessons. | Place direction labels next to the lattice links. Check that they remain readable at print size. A static drawing differs from a timed presentation. |
| [Cleveland and McGill, JASA 79(387), 531-554, 1984](https://doi.org/10.1080/01621459.1984.10478080) investigate how people judge graphical encodings. | Use aligned positions on a common scale for small differences. Direction still matters in a flow field. Provide exact figures in text or a table when rounding affects the conclusion. |
| [Rougier, Droettboom and Bourne, PLoS Computational Biology 10(9), e1003833, 2014](https://doi.org/10.1371/journal.pcbi.1003833) give practical figure-design advice. | Choose detail for the reader and medium. A plot for a projected talk needs a separate size and contrast check in a book. This is editorial advice. |
| [Mensh and Kording, PLOS Computational Biology 13(9), e1005619, 2017](https://doi.org/10.1371/journal.pcbi.1005619) explain how a paper can connect a question, its answer and the implications. | Carry the same quantity from the opening question to the closing sentence. The advice concerns scientific papers. Our adaptation to problem sets is a local choice. |

The [US Institute of Education Sciences practice guide](https://ies.ed.gov/ncee/wwc/PracticeGuide/1)
supports alternating examples with problems and linking concrete and
abstract representations. For mathematical procedures the
[MIT 6.006 syllabus](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/pages/syllabus/)
asks for an explanation, illustration, correctness argument and cost.
[Cormen et al., fourth edition](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/)
pair prose with language-independent pseudocode. We add explicit failure
behaviour, units, indexing and a trace to the implementation. These additions help a reader trace a printed procedure to the code.

Use [a second visual cue alongside colour](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)
and give a [text explanation of a complex figure](https://www.w3.org/WAI/tutorials/images/complex/).
The explanation should tell a reader what changes and which values matter.
These web accessibility principles inform design. Printed contrast,
reading order and the accessibility of the delivered PDF need separate
inspection.

## Six worked comparisons

### I.3. Which amplitudes did the microphone record?

[Row 46, Fourier analysis](../../../../book/canonical/band1/ch03_mathematische_grundlagen.tex)
covers the signal, the picture, the transform and convolution.

**Before.** The opening names the 50 and 200 Hz components. The recursion
requires a power of two and returns an unscaled transform. A reader still
has to connect seconds, sampled indices and plotted amplitudes and decide
how to handle an inadmissible length.

**After.** Sample `cos(2 pi 50 t) + 0.5 cos(2 pi 200 t)` at 4000 Hz.
With 160 points the spacing is 25 Hz. The positive peaks are at indices
2 and 8. Dividing the direct transform by 160 gives magnitudes 0.5 and
0.25. Doubling these interior bins yields one-sided amplitudes 1 and 0.5.
Keep the DC bin and, for even length, the Nyquist bin single. The time
window lasts 40 ms and omits the repeated endpoint. The book's radix-2
recursion must reject 160. The direct transform accepts it.

**Try.** Multiply the polynomials with coefficients `[1,2]` and `[3,4]`.
Their coefficients are `[3,10,8]`. At circular length two the 8 adds to
the 3, giving `[11,10]`. Zero padding to length three suffices for linear
convolution using a general DFT. A radix-2 implementation can use four.

### I.8. Can the pendulum have the right length and the wrong velocity?

[Rows 119 and 123, acceleration constraint and RATTLE](../../../../book/canonical/band1/ch08_dae_zwangsbedingungen.tex)
pair a revised derivation with an unchanged hand calculation.

**Before.** Replacing `q^T q` by `ell^2` while eliminating the multiplier
is valid on the circle. Applying that substitution to a drifting state
hides the assumption that makes it valid.

**After.** For nonzero `q`, solve
`lambda = m (v^T v + q^T a)/(q^T q)`. In SI units let `m=ell=1`,
`q=(1,0)`, `v=(0,2)` and `a=(0,-9.81)`. Both `g=(q^T q-ell^2)/2` and
`q^T v` vanish. A 0.1 s free prediction gives `(1,0.15095)` m.
Project along the old normal. The nearby root has
`x=sqrt(1-0.15095^2)` m, about 0.9885414 m. Check tangency again after
the second half kick.

**Try.** Adding 0.1 m/s radially leaves the initial length intact but
gives `q^T v=0.1` square metres per second. Separately put `q=(1.1,0)` m
and restore the tangential velocity. The multiplier is then `4/1.21`
in SI units. Using 4 leaves an acceleration-constraint residual of
`4-4(1.21)=-0.84` square metres per second squared. This off-circle diagnostic starts from an
inconsistent position.

### II.7. Whose clock changes at an event?

[Row 265, local Taylor shift](../../../../book/canonical/band2/ch17_qss_hoeherer_ordnung.tex)
uses the same binomial translation as
[the polynomial helper](../../../../argesim_benchmarks/solvers/_polynomial.py).

**Before.** A neighbour message seemed to require changing every live
polynomial's origin. This obscured which appointments stay valid.

**After.** Take `p(s)=1+2s-s^2` with dimensionless local time.
At elapsed time `1/2`, the translated coefficients in ascending order
are `[7/4,1,-1]`. At the next offset `1/4`, both `p(3/4)` and the
translated polynomial at `1/4` give `31/16`. A neighbour can read a
translated copy. An unaffected component keeps its original clock,
version and appointment in the sparse teaching algorithm.

**Try.** Changing the origin and keeping the old coefficients gives
`p(1/4)=23/16`. At a tie, collect all due updates before recomputing
dependent slopes. Reject an obsolete version before advancing time.
The chapter's two-component tie at `1/4` and stale appointment at `5/4`
exercise this rule. The arithmetic establishes polynomial translation.
Equivalence of a general coupled event calendar to the dense scan
remains unverified.

### II.11. Which value returns from the moving lid?

[Rows 339 and 341, halfway reflection and the D2Q9 step](../../../../book/canonical/band2/ch21_pde_lbm_solver.tex)
distinguish the direction of travel from the index that receives the value.

**Before.** The C++ loop performs the signed correction. Recovering the
buffer lifetime, density requirement and wall rule required reading its
indices and the surrounding text together.

**After.** Read nine old populations and check that their density is
positive before dividing. Collide locally. Stream into a distinct buffer.
For an outgoing link across the top write `f_i^* - 6 w_i rho c_{ix} U`
at its origin in the opposite direction. With lattice values
`w_i=1/36`, `rho=1.2`, `U=0.05` and `f_i^*=1/30`, an outgoing
northeast link returns `7/300`. A northwest link returns `13/300`.
The sum of these two corrections is zero. Swap buffers after all writes.

**Try.** At a top corner five links leave the fluid. Three cross the
lid, including the diagonal that crosses two boundaries. The other two
cross only a stationary side. Applying both rules to the diagonal gives
two competing writes. Using unit density instead changes the magnitude
from `1/100` to `1/120`. This control checks the local-density convention
in this kernel. It says nothing about a converged cavity solution.

### III.7 and III.8. What does a heat layer guarantee?

[Row 482, physical constraints](../../../../book/canonical/band3/ch29_sciml_grundlagen_c18.tex)
is retained. [Rows 494 and 495, modal reference and ring](../../../../book/canonical/band3/ch30_neural_operators.tex)
separate the input domain from the implementation.

**Before.** The spectral implementation described disjoint upper and
lower bands for all heights of at least two. The existing heat example
also needs a check on which boundary conditions survive a spectral step.

**After.** For a 1 m rod with zero end temperatures relative to the
reference, diffusivity 0.1 square metres per second and time 0.2 s,
multiply each initial sine amplitude by `exp(-0.02(k pi)^2)`.
The first two amplitudes, 1 and 0.5 K, become 0.82087 and 0.22702 K.
This is the analytical reference. Multiplying a finite network output
by `xi(1-xi)`, where `xi=x/L`, fixes the boundary values. Even the
identically zero output then satisfies the boundary and the homogeneous
PDE while missing this initial profile.

**Try.** A nonzero constant survives heat evolution on a periodic ring.
It violates the rod's prescribed end values. In a separate storage check,
request two vertical modes on a height-two grid. Both writes cover rows
0 and 1, so the second replaces the first. For height 13 and six modes,
rows 0-5 and 7-12 are disjoint. A real-signal convention for DC and
Nyquist does not imply real-only weights in a stored model. Neither
check establishes prediction accuracy on a new geometry.

### III.11. Does limiting the first force change the next move?

[Rows 557 and 559, the switching criterion and the two-step problem](../../../../book/canonical/band3/ch33_mpc_kranregelung_c13.tex)
distinguish a revised interpretation from a retained calculation.

**Before.** Specifying SI units can suggest a universal scale for a
state error. The reduced example also offers a tempting shortcut. Clip
the first move and leave the free second move in place.

**After.** In the reduced two-step problem set
`H_{11}=2.1625`, `H_{12}=H_{21}=0.71875`, `H_{22}=0.50625` and
`g=(-5,-1.25)`. The free solution to `H u=-g` is approximately
`(2.8241,-1.5404)` N. The magnitude limit is 1.5 N and each move from
the preceding force is limited to 1 N, starting from zero. At `u_0=1`
the second stationarity equation gives
`u_1=(1.25-0.71875)/0.50625=85/81` N. Both bounds hold. The multiplier
of the first upper rate constraint is `26999/12960>0`. Together with
`H_{11}>0` and `det(H)=14801/25600>0`, this certifies the optimum.

**Try.** Keeping the free second force violates both its magnitude and
its allowed change. For the distinct switching test, a pure 0.01 m
position error contributes 0.01 to the unweighted norm. Expressing the
same displacement in millimetres gives 10. Normalise each component by
a declared scale before comparing units. The book's unweighted threshold
is empirical and tied to its original units. The reduced optimum does
not certify a closed-loop crane experiment.

## A review that can fail

Run `python3 scripts/refresh_v12_inventories.py --check` from the repository
root with the historical Git objects available. Compare the rows above
with the actual spans before accepting their provenance. The existing
[source checks](../../../../tests/test_v12_source_contracts.py) include
listing spans, worked residuals, numerical profiles and diagram edges.
A matching hash establishes identity. An independent reader must still
test the meaning of the object.

| Review question | Reproducible check | What the reader must decide |
| --- | --- | --- |
| Can I read the derivation in order? | Resolve definition, equation and figure labels. Compare the printed inputs with the units and scales used in the control. | Locate the first use of each symbol. Explain why each assumption licenses the next step. |
| Can I obtain the same numerical claim? | Record method, model, input version, grid, output time, quantity, unit, reference, norm and rounding. Recompute the displayed value using the declared precision. | Hold all but one factor fixed. Decide whether the result supports the sentence. A displacement comparison alone cannot establish conservation of energy. |
| Does the procedure cover the input? | Trace a normal case, a boundary and a rejected input. Check control flow, ties, updates, termination, costs and the corresponding executable test. | Reconstruct the invariant without reading the implementation first. Explain a mismatch even if the listing is byte-identical. |
| Can a reader interpret the figure without colour? | Match figure ID, generator, input digest, caption, axes or nodes and units. Check for duplicate labels and missing assets. | Read it at actual size and in grey. Trace a curve by line style or a path by arrows. State the same conclusion using the accompanying text. |
| Can the reader tell how the result was obtained? | Separate a schematic, an analytic control, a reported archive value, a fresh execution and an open hypothesis. Link each to its source and rights disposition. | Explain the limit on reuse and name the evidence needed to make a stronger claim. |
| Is the worked step teachable? | Record the example and one changed input along with the expected discrepancy. Keep the question, figure and conclusion in reading order. | Solve without the answer, identify the first ambiguity and explain the counterexample. A reading score cannot replace this test. |

For a pilot, record the revision, span, expected and observed results,
severity, proposed action and recheck for each decision. Give priority
to an incorrect numerical conclusion, then a procedure whose domain or
failure path changes the result. A missing input remains unverified.
The [earlier pilot](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/133#issuecomment-7479061304)
covered selected facets. The present examples are author controls for
a fresh independent reading. Printed pages and general calendar parity
remain separate questions.
