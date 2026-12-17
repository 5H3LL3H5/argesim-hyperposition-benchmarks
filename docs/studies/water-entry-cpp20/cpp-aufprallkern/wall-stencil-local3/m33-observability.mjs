// Exact dyadic geometry oracle; test-only, not a reconstruction.
const S=1n<<120n;
export function observe(pieces){
 let V=0n,X2=0n,X3=0n,last=-1n;
 for(const [a,b] of pieces){
  if(!(0n<=a&&last<a&&a<b&&b<=S))throw Error("invalid or unmerged pieces");
  V+=b-a;X2+=b*b-a*a;X3+=b*b*b-a*a*a;last=b;
 }
 return [V,X2,X3,pieces.length];
}
export function run(){
 let count=0;
 for(const exp of [3n,10n,70n]){
  const e=S>>exp;
  const one=[[S/2n-e/2n,S/2n+e/2n]];
  const two=[[S/4n-e/4n,S/4n+e/4n],[3n*S/4n-e/4n,3n*S/4n+e/4n]];
  const a=observe(one),b=observe(two);
  if(a[0]!==e||a[0]!==b[0]||a[1]!==b[1]||a[2]>=b[2]||a[3]!==1||b[3]!==2)throw Error("counterexample");
  ++count;
  const reflect=pieces=>pieces.map(([x,y])=>[S-y,S-x]).reverse();
  if(String(observe(reflect(two)))!==String(b))throw Error("reflection");
  ++count;
 }
 let rejected=false;try{observe([[1n,4n],[3n,5n]]);}catch{rejected=true;}
 if(!rejected)throw Error("overlap accepted");
 return count+1;
}
console.log("M33 exact geometry controls: "+run()+" succeeded");
