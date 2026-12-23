# Parallel code tasks

Use this reference when two or more code tasks run at the same time (independent, with non-overlapping file lists). Each task gets its own worktree and branch, and you merge them one at a time into the work branch, which stays checked out in the main checkout.

## Procedure

1. **Set up.** If the main checkout is on the default branch, make the work branch with `git switch -c <work>`. Then, for each task:

   ```bash
   git worktree add "<absolute record path>/worktrees/<agent name>" -b <agent name> <work>
   ```

   Run `dispatch.sh` from the worktree folder, for the worker and later for its reviewer. The worktree has no ignored files, so the task file gives three more things:
   - the worktree path,
   - the setup command (dependencies, `.env`), and
   - absolute paths for all files of the record.

2. **Review.** Do step 7 ([`references/review.md`](review.md)) for each task, with all Git commands run in its worktree. The summary path in a RESULT line is absolute, because the record folder is not in the worktree.

3. **Merge** each task after you accept it, from the main checkout:

   ```bash
   git merge --no-ff <agent name>
   ```

   On a conflict, run `git merge --abort`, and send the original agent a rework round: merge `<work>` into its branch, resolve the conflict, and run its checks again. Review the resolution, then merge. Reason: the agent knows the code, and a resolution by you is a change that nobody reviews.

4. **Verify the merged result.** After the last merge, dispatch a verification task in the main checkout: the full test suite, and the end-to-end check of the goal. Reason: each task passed its checks without the changes of the others. Send a failure to the agent whose change causes it, as a new round: it first merges `<work>` into its branch, and you merge the accepted fix as in item 3.

5. **Clean up** after the verification passes and the user agreed to close the tabs of these agents (step 9):

   ```bash
   git worktree remove <path>
   git branch -d <agent name>
   ```

   If Git refuses, work is not saved or not merged: look at it, and do not use `--force` or `-D`. Keep the record folder.

The merges go to the local work branch only. A merge into the default branch needs the authorization of the user.
