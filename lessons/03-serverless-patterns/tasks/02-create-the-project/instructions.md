## Create the project with cdk init

As before, you start from an empty folder. In the terminal:

::: python
```bash
mkdir user-profile
cd user-profile
cdk init app --language python
```

When it's finished, switch the terminal to the project's virtual environment:

```bash
source .venv/bin/activate
```

(On Windows: `.venv\Scripts\activate`.) Your prompt now starts with `(.venv)`.

`cdk init` named everything after the folder: the stack class is `UserProfileStack`, in `user_profile/user_profile_stack.py`.
:::
::: typescript
```bash
mkdir user-profile
cd user-profile
cdk init app --language typescript
```

`cdk init` named everything after the folder: the stack class is `UserProfileStack`, in `lib/user-profile-stack.ts`, and the entry point is `bin/user-profile.ts`.
:::

### Rename the stack

::: python
Open `user-profile/app.py`. Change the construct ID from `"UserProfileStack"` to `"UserProfile-Python"`, and delete the long comments:

```python
UserProfileStack(app, "UserProfile-Python")
```
:::
::: typescript
Open `user-profile/bin/user-profile.ts`. Change the construct ID from `'UserProfileStack'` to `'UserProfile-TypeScript'`, and delete the long comments:

```typescript
new UserProfileStack(app, "UserProfile-TypeScript");
```
:::

Check the new name:

```bash
cdk ls
```

It should print `UserProfile-{Language}`. Then press **Check**.
