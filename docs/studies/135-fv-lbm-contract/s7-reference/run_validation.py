#!/usr/bin/env python3
"""Run unchanged archived tests plus new independent/runtime tests offline."""
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest

import numpy as np
import scipy

ROOT=Path(__file__).resolve().parent


class RecordedResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.records=[]; self._started={}
    def startTest(self,test):
        self._started[test.id()]=time.perf_counter(); super().startTest(test)
    def _record(self,test,status,detail=None):
        self.records.append({"id":test.id(),"status":status,
                             "wall_seconds":time.perf_counter()-self._started[test.id()],"detail":detail})
    def addSuccess(self,test):
        super().addSuccess(test); self._record(test,"PASS")
    def addFailure(self,test,err):
        super().addFailure(test,err); self._record(test,"FAIL",self._exc_info_to_string(err,test))
    def addError(self,test,err):
        super().addError(test,err); self._record(test,"ERROR",self._exc_info_to_string(err,test))
    def addSkip(self,test,reason):
        super().addSkip(test,reason); self._record(test,"SKIP",reason)


def load_file(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec); sys.modules[name]=module
    spec.loader.exec_module(module)
    return unittest.defaultTestLoader.loadTestsFromModule(module)


def main():
    os.chdir(ROOT); (ROOT/'results').mkdir(exist_ok=True)
    suites=[('upstream_contract','sources/test_fv_lbm_contract.py'),
            ('exact_audit','audit/test_kin27_exact.py'),
            ('s7_runtime','test_s7_reference.py'),
            ('certificate_audit','audit/test_runtime_certificate_audit.py')]
    suite=unittest.TestSuite(load_file(name,ROOT/path) for name,path in suites)
    stream=io.StringIO(); start=time.perf_counter(); cpu=time.process_time()
    result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=RecordedResult).run(suite)
    wall=time.perf_counter()-start; cpu=time.process_time()-cpu
    (ROOT/'results/test_results.txt').write_text(stream.getvalue())
    data={"status":"PASS" if result.wasSuccessful() else "FAIL", "tests":result.testsRun,
          "failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),
          "wall_seconds":wall,"cpu_seconds":cpu,"records":result.records,
          "counts_by_suite":{name:sum(x['id'].startswith(name+'.') for x in result.records) for name,_ in suites},
          "environment":{"python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,
                         "platform":platform.platform(),"machine":platform.machine(),
                         "float64_eps":float(np.finfo(np.float64).eps),
                         "OPENBLAS_NUM_THREADS":os.environ.get('OPENBLAS_NUM_THREADS'),
                         "OMP_NUM_THREADS":os.environ.get('OMP_NUM_THREADS')},
          "scope":"isolated algebra/optimization only; no CFD, training, network, or repository operations"}
    (ROOT/'results/test_results.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(stream.getvalue()); print(json.dumps({k:v for k,v in data.items() if k not in ('records','environment')},indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':
    raise SystemExit(main())
