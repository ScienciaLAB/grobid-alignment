```shell
curl -X POST "https://lfoppiano--generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the text of this formula in Latex format. Only respond with the content." \     
  -F "image=@/Users/lfoppiano/Downloads/formula1.png"
```

```shell
 curl -X POST "https://lfoppiano--generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the text of this formula in Latex format. Only respond with the content." \
  -F "image=@/Users/lfoppiano/Downloads/formula2.png"
```