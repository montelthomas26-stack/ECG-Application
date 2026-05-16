from fastapi import APIRouter, HTTPException, Depends
# add imports for auth dependencies

router = APIRouter(prefix="/auth", tags=["Authentication"])

# router.post for login

# router.post for register