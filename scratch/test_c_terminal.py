import sys
sys.path.insert(0, ".")
from app.services.terminal_manager import TerminalSessionManager
import time

code = '''#include <stdio.h>
int main() {
    int a = 10
    printf("%d", a);
    return 0;
}
'''

res = TerminalSessionManager.start_session(code, 'C', 1)
print('Start res:', res)
time.sleep(1.5)
out = TerminalSessionManager.get_output(res['execution_id'], 0, 1)
print('Output stdout:', repr(out.get('stdout')))
print('Exit code:', out.get('exit_code'))
print('Is running:', out.get('is_running'))
