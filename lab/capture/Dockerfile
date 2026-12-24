# tshark publishes no image of its own, so this installs Alpine's package.
FROM alpine:3.24@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
RUN apk add --no-cache tshark
ENTRYPOINT ["tshark"]
