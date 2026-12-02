'use strict';

const path = require('node:path');
const { execFileSync } = require('node:child_process');

execFileSync(process.env.PYTHON || 'python3', [
  path.join(__dirname, 'rebuild_history_task_pdfs.py'),
  '--write',
], { stdio: 'inherit' });

require('./build_current_task_pdfs_original.cjs');
