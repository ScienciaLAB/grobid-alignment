# Examples of equation extraction 

## Example 1

![](input/formula1.png)

```json
{
  "answer": "$$R ^ { \\prime } = R e x p ( - 2 c _ { f } x ) + \\left( D _ { F } - S W L \\right) ( 1 - e x p ( - 2 c _ { f } x ) ) \\quad \\quad \\tag { 2 }$$",
  "request_id": "a010d785-7129-4ebd-8e3f-c2cb809923c2",
  "processing_time": 1.9
}
```

```shell
curl -X POST "https://lfoppiano--generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the text of this formula in Latex format. Only respond with the content." \     
  -F "image=@/Users/lfoppiano/Downloads/formula1.png"
```

## Example 2

![](input/formula2.png)

```json
{
  "answer": "$$x = \\frac { 2 V _ { b e r m } } { D _ { F } } \\left( 1 - \\frac { S W L } { D _ { F } } \\right) \\tag { 3 }$$",
  "request_id": "1d25c978-6dd5-4d79-96fe-2bf077145bf5",
  "processing_time": 1.36
}
```


```shell
 curl -X POST "https://lfoppiano--generate.modal.run" \
  -H "Content-Type: multipart/form-data" \
  -F "question=You are an expert Latex assistant. Extract the text of this formula in Latex format. Only respond with the content." \
  -F "image=@/Users/lfoppiano/Downloads/formula2.png"
```
